#!/usr/bin/env python3
"""Vacancy scanner for Offerward. Standard library only.

Collects open vacancies from sources that publish them for programs to read:

    company career pages hosted on Greenhouse, Lever, Ashby, SmartRecruiters, Recruitee
    remote-job boards with a public feed: Remotive, Remote OK, Himalayas, Jobicy, Arbeitnow, Working Nomads

It filters them by the title and location rules in my/search.json, drops what
is already in the tracker and writes the rest to my/search/scan-YYYY-MM-DD.csv.

    python3 tools/scan.py                     scan with my/search.json
    python3 tools/scan.py --config other.json
    python3 tools/scan.py --all               keep vacancies already in the tracker too

It does not log in anywhere and does not touch sites that forbid automated
collection; those are read in the person's own browser. Run it once a day at
most: the feeds change slowly, and their owners keep them open as a courtesy.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import datetime as dt
import json
import re
import shutil
import ssl
import subprocess
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tracker as T  # noqa: E402

Job = dict[str, str]
Config = dict

ROOT = Path(__file__).resolve().parent.parent
USER_AGENT = "offerward/1.0 (personal job search; open source)"
OUTPUT_FIELDS = ["company", "title", "location", "url", "source", "posted", "known"]
TIMEOUT_SECONDS = 25
PARALLEL_REQUESTS = 6
GONE = (404, 410)
SMARTRECRUITERS_PAGE = 100
SMARTRECRUITERS_LIMIT = 1000
HIMALAYAS_PAGE = 20

_ssl_context: ssl.SSLContext | None = None
_use_curl = False


# ---------- fetching ----------


def _download(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS, context=_ssl_context) as response:
        return response.read()


def _download_with_curl(url: str) -> bytes | None:
    """Fetch through the system `curl`. Returns None when the page does not exist."""
    command = ["curl", "-sS", "-L", "--max-time", str(TIMEOUT_SECONDS), "-A", USER_AGENT, "-w", "\n%{http_code}", url]
    result = subprocess.run(command, capture_output=True, check=False)
    if result.returncode:
        raise RuntimeError(result.stderr.decode("utf-8", "ignore").strip() or f"curl exit {result.returncode}")
    body, _, status = result.stdout.rpartition(b"\n")
    code = int(status.strip() or 0)
    if code in GONE:
        return None
    if not 200 <= code < 300:
        raise RuntimeError(f"HTTP {code}")
    return body


def fetch_json(url: str):
    """GET a JSON document. Returns None when the page does not exist.

    Some Python installs ship without root certificates. Verification is never
    switched off: the code tries the `certifi` bundle if it is installed, and
    then the system `curl`, which uses the operating system's certificates.
    """
    global _ssl_context, _use_curl
    if not _use_curl:
        try:
            return json.loads(_download(url))
        except urllib.error.HTTPError as error:
            if error.code in GONE:
                return None
            raise
        except urllib.error.URLError as error:
            if not isinstance(error.reason, ssl.SSLError):
                raise
            try:
                import certifi  # optional; only used when Python lacks root certificates

                _ssl_context = ssl.create_default_context(cafile=certifi.where())
                return json.loads(_download(url))
            except (ImportError, urllib.error.URLError):
                if not shutil.which("curl"):
                    raise RuntimeError(
                        "This Python has no root certificates. On macOS run 'Install Certificates.command' "
                        "from the Python folder; elsewhere install the 'certifi' package."
                    ) from error
                _use_curl = True
    body = _download_with_curl(url)
    return None if body is None else json.loads(body)


# ---------- one vacancy ----------


def job(company, title, location, url, source: str, posted="") -> Job:
    """Build a vacancy record from whatever the source returned."""

    def text(value) -> str:
        return str(value or "").strip()

    return {
        "company": text(company),
        "title": text(title),
        "location": text(location),
        "url": text(url),
        "source": source,
        "posted": text(posted)[:10],
        "known": "",
    }


def date_from_timestamp(value) -> str:
    """Turn a Unix timestamp in seconds or milliseconds into YYYY-MM-DD."""
    try:
        number = int(value)
    except (TypeError, ValueError):
        return ""
    seconds = number / 1000 if number > 10**11 else number
    try:
        return dt.datetime.fromtimestamp(seconds, dt.timezone.utc).date().isoformat()
    except (OverflowError, OSError, ValueError):
        return ""


def join_present(parts: list, separator: str) -> str:
    return separator.join(str(part) for part in parts if part)


# ---------- company career pages ----------


def greenhouse(slug: str) -> list[Job] | None:
    data = fetch_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs")
    if data is None:
        return None
    return [
        job(
            item.get("company_name") or slug,
            item.get("title"),
            (item.get("location") or {}).get("name"),
            item.get("absolute_url"),
            "greenhouse",
            item.get("first_published") or item.get("updated_at"),
        )
        for item in data.get("jobs", [])
    ]


def lever(slug: str) -> list[Job] | None:
    data = fetch_json(f"https://api.lever.co/v0/postings/{slug}?mode=json")
    if data is None:
        return None
    jobs = []
    for item in data:
        categories = item.get("categories") or {}
        other_locations = ", ".join(categories.get("allLocations") or [])
        location = join_present([categories.get("location"), other_locations, item.get("workplaceType")], " | ")
        posted = date_from_timestamp(item.get("createdAt"))
        jobs.append(job(slug, item.get("text"), location, item.get("hostedUrl"), "lever", posted))
    return jobs


def ashby(slug: str) -> list[Job] | None:
    data = fetch_json(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
    if data is None:
        return None
    jobs = []
    for item in data.get("jobs", []):
        if item.get("isListed") is False:
            continue
        locations = [item.get("location")]
        locations += [extra.get("location") for extra in item.get("secondaryLocations") or []]
        if item.get("isRemote"):
            locations.append("Remote")
        location = join_present(locations, " | ")
        jobs.append(job(slug, item.get("title"), location, item.get("jobUrl"), "ashby", item.get("publishedAt")))
    return jobs


def smartrecruiters(slug: str) -> list[Job] | None:
    jobs: list[Job] = []
    for offset in range(0, SMARTRECRUITERS_LIMIT, SMARTRECRUITERS_PAGE):
        page = fetch_json(
            f"https://api.smartrecruiters.com/v1/companies/{slug}/postings?limit={SMARTRECRUITERS_PAGE}&offset={offset}"
        )
        if page is None:
            return None
        for item in page.get("content", []):
            place = item.get("location") or {}
            location = join_present([place.get("city"), place.get("country")], ", ")
            if place.get("remote"):
                location = join_present([location, "Remote"], " | ")
            company = (item.get("company") or {}).get("name") or slug
            url = f"https://jobs.smartrecruiters.com/{slug}/{item.get('id')}"
            jobs.append(job(company, item.get("name"), location, url, "smartrecruiters", item.get("releasedDate")))
        if offset + SMARTRECRUITERS_PAGE >= int(page.get("totalFound") or 0):
            break
    return jobs


def recruitee(slug: str) -> list[Job] | None:
    data = fetch_json(f"https://{slug}.recruitee.com/api/offers/")
    if data is None:
        return None
    jobs = []
    for item in data.get("offers", []):
        location = join_present([item.get("city"), item.get("country")], ", ")
        if item.get("remote"):
            location = join_present([location, "Remote"], " | ")
        company = item.get("company_name") or slug
        jobs.append(
            job(company, item.get("title"), location, item.get("careers_url"), "recruitee", item.get("published_at"))
        )
    return jobs


BOARDS: dict[str, Callable[[str], list[Job] | None]] = {
    "greenhouse": greenhouse,
    "lever": lever,
    "ashby": ashby,
    "smartrecruiters": smartrecruiters,
    "recruitee": recruitee,
}


# ---------- remote-job feeds ----------


def remotive(config: Config) -> list[Job]:
    jobs = []
    for query in config.get("queries") or [""]:
        suffix = f"?search={quote(query)}" if query else ""
        data = fetch_json(f"https://remotive.com/api/remote-jobs{suffix}") or {}
        jobs += [
            job(
                item.get("company_name"),
                item.get("title"),
                item.get("candidate_required_location"),
                item.get("url"),
                "remotive",
                item.get("publication_date"),
            )
            for item in data.get("jobs", [])
        ]
    return jobs


def remoteok(_config: Config) -> list[Job]:
    data = fetch_json("https://remoteok.com/api") or []
    return [
        job(
            item.get("company"),
            item.get("position"),
            item.get("location") or "Remote",
            item.get("url"),
            "remoteok",
            item.get("date"),
        )
        for item in data
        if isinstance(item, dict) and item.get("position")
    ]


def himalayas(config: Config) -> list[Job]:
    jobs = []
    pages = int(config.get("himalayas_pages", 5))
    for offset in range(0, pages * HIMALAYAS_PAGE, HIMALAYAS_PAGE):
        data = fetch_json(f"https://himalayas.app/jobs/api?limit={HIMALAYAS_PAGE}&offset={offset}") or {}
        items = data.get("jobs") or []
        if not items:
            break
        for item in items:
            countries = item.get("locationRestrictions") or []
            location = ", ".join(map(str, countries)) if countries else "Worldwide"
            url = item.get("applicationLink") or item.get("guid")
            posted = date_from_timestamp(item.get("pubDate"))
            jobs.append(job(item.get("companyName"), item.get("title"), location, url, "himalayas", posted))
    return jobs


def jobicy(config: Config) -> list[Job]:
    jobs = []
    for query in config.get("queries") or [""]:
        suffix = f"&tag={quote(query)}" if query else ""
        data = fetch_json(f"https://jobicy.com/api/v2/remote-jobs?count=50{suffix}") or {}
        jobs += [
            job(
                item.get("companyName"),
                item.get("jobTitle"),
                item.get("jobGeo"),
                item.get("url"),
                "jobicy",
                item.get("pubDate"),
            )
            for item in data.get("jobs", [])
        ]
    return jobs


def arbeitnow(_config: Config) -> list[Job]:
    data = fetch_json("https://www.arbeitnow.com/api/job-board-api") or {}
    jobs = []
    for item in data.get("data", []):
        location = join_present([item.get("location"), "Remote" if item.get("remote") else ""], " | ")
        posted = date_from_timestamp(item.get("created_at"))
        jobs.append(job(item.get("company_name"), item.get("title"), location, item.get("url"), "arbeitnow", posted))
    return jobs


def workingnomads(_config: Config) -> list[Job]:
    data = fetch_json("https://www.workingnomads.com/api/exposed_jobs/") or []
    return [
        job(
            item.get("company_name"),
            item.get("title"),
            item.get("location") or "Remote",
            item.get("url"),
            "workingnomads",
            item.get("pub_date"),
        )
        for item in data
        if isinstance(item, dict)
    ]


FEEDS: dict[str, Callable[[Config], list[Job]]] = {
    "remotive": remotive,
    "remoteok": remoteok,
    "himalayas": himalayas,
    "jobicy": jobicy,
    "arbeitnow": arbeitnow,
    "workingnomads": workingnomads,
}


# ---------- collecting and filtering ----------


def any_of(patterns: list[str] | None) -> re.Pattern | None:
    """One case-insensitive pattern that matches if any of the given ones does."""
    kept = [pattern for pattern in (patterns or []) if pattern]
    return re.compile("|".join(f"(?:{pattern})" for pattern in kept), re.IGNORECASE) if kept else None


def collect(config: Config) -> tuple[list[Job], list[str], int]:
    """Read every configured source. Returns (vacancies, notes for the person, sources read)."""
    notes: list[str] = []
    pending = []
    with concurrent.futures.ThreadPoolExecutor(PARALLEL_REQUESTS) as pool:
        for kind, slugs in (config.get("boards") or {}).items():
            if kind not in BOARDS:
                notes.append(f"unknown board type '{kind}' (known: {', '.join(BOARDS)})")
                continue
            pending += [(f"{kind}:{slug}", pool.submit(BOARDS[kind], slug)) for slug in slugs]
        for name in config.get("feeds") or []:
            if name not in FEEDS:
                notes.append(f"unknown feed '{name}' (known: {', '.join(FEEDS)})")
                continue
            pending.append((name, pool.submit(FEEDS[name], config)))

        jobs: list[Job] = []
        for name, future in pending:
            try:
                found = future.result()
            except Exception as error:  # one broken source must not stop the scan
                notes.append(f"{name}: failed ({error})")
                continue
            if found is None:
                notes.append(f"{name}: no such board, remove it from the config")
            else:
                jobs += found
    return jobs, notes, len(pending)


@dataclass
class Filters:
    """The rules from my/search.json, compiled once."""

    title_any: re.Pattern | None
    title_none: re.Pattern | None
    location_any: re.Pattern | None
    location_none: re.Pattern | None
    max_age_days: int | None

    @classmethod
    def from_config(cls, config: Config) -> Filters:
        max_age = config.get("max_age_days")
        return cls(
            title_any=any_of(config.get("title_any")),
            title_none=any_of(config.get("title_none")),
            location_any=any_of(config.get("location_any")),
            location_none=any_of(config.get("location_none")),
            max_age_days=int(max_age) if max_age else None,
        )

    def accepts(self, vacancy: Job, today: dt.date) -> bool:
        title, location = vacancy["title"], vacancy["location"]
        if not title or not vacancy["url"]:
            return False
        if self.title_any and not self.title_any.search(title):
            return False
        if self.title_none and self.title_none.search(title):
            return False
        if self.location_any and not self.location_any.search(location):
            return False
        if self.location_none and self.location_none.search(location):
            return False
        posted = T.parse_date(vacancy["posted"])
        too_old = bool(self.max_age_days and posted and (today - posted).days > self.max_age_days)
        return not too_old


def run(config: Config, keep_known: bool, tracker_folder: Path) -> tuple[list[Job], list[str]]:
    """Collect, filter, drop repeats and mark what the tracker already has."""
    jobs, notes, sources = collect(config)
    filters = Filters.from_config(config)
    today = T.parse_date(T.today())
    tracked = T.load_apps(tracker_folder)
    tracked_links = {T.normalize_url(row["url"]) for row in tracked if row["url"]}
    tracked_jobs = [(T.normalize_company(row["company"]), row["role"]) for row in tracked]

    seen: set[tuple[str, str]] = set()
    matching: list[Job] = []
    for vacancy in jobs:
        if not filters.accepts(vacancy, today):
            continue
        company = T.normalize_company(vacancy["company"])
        fingerprint = (company, " ".join(sorted(T.words(vacancy["title"]))))
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        same_link = T.normalize_url(vacancy["url"]) in tracked_links
        same_job = any(company == name and T.similar_role(role, vacancy["title"]) for name, role in tracked_jobs)
        if same_link or same_job:
            if not keep_known:
                continue
            vacancy["known"] = "yes"
        matching.append(vacancy)

    matching.sort(key=lambda vacancy: vacancy["posted"] or "0000", reverse=True)
    notes.insert(0, f"{sources} sources read, {len(jobs)} vacancies seen, {len(matching)} match the filters")
    return matching, notes


# ---------- command line ----------


def load_config(path: Path) -> Config:
    if not path.exists():
        sys.exit(f"No config at {path}. Copy templates/search.example.json to my/search.json and edit it.")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        sys.exit(f"{path} is not valid JSON: {error}")


def main() -> None:
    T.use_utf8_output()
    parser = argparse.ArgumentParser(description="Scan public vacancy feeds with the filters from my/search.json.")
    parser.add_argument("--config", default=str(ROOT / "my" / "search.json"))
    parser.add_argument("--data", help="tracker folder (default: my/tracker)")
    parser.add_argument("--out", help="output CSV (default: my/search/scan-YYYY-MM-DD.csv)")
    parser.add_argument("--all", action="store_true", help="keep vacancies that are already in the tracker")
    parser.add_argument("--show", type=int, default=25, help="how many to print")
    args = parser.parse_args()

    matching, notes = run(load_config(Path(args.config)), args.all, T.data_dir(args))
    output = Path(args.out) if args.out else ROOT / "my" / "search" / f"scan-{T.today()}.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    with open(output, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=OUTPUT_FIELDS)
        writer.writeheader()
        writer.writerows(matching)

    for note in notes:
        print(note)
    for vacancy in matching[: args.show]:
        posted = vacancy["posted"] or " " * 10
        print(f"{posted}  {vacancy['company']} — {vacancy['title']}  [{vacancy['location']}]  {vacancy['url']}")
    if len(matching) > args.show:
        print(f"... and {len(matching) - args.show} more")
    print(f"Saved to {output}")
    print("These passed only the title and location filters. Read each posting in full before scoring it.")


if __name__ == "__main__":
    main()
