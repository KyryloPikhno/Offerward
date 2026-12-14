#!/usr/bin/env python3
"""Application tracker for Offerward. Standard library only.

Every application, skip and message lives in three CSV files:

    my/tracker/applications.csv   one row per vacancy (the pipeline)
    my/tracker/events.csv         append-only history (what happened when)
    my/tracker/outreach.csv       messages to people (referrals, managers, recruiters)

Use this tool instead of editing the CSV by hand: it checks for duplicates,
keeps dates consistent, copies the file before each write and writes
atomically, so a crash cannot leave half a file.

    python3 tools/tracker.py init
    python3 tools/tracker.py add --company Acme --role "Data Analyst" --url https://... --source linkedin
    python3 tools/tracker.py apply A001 --channel company-site --cv senior
    python3 tools/tracker.py stage A001 interview --note "tech round on Friday"
    python3 tools/tracker.py close A001 rejected --reason "chose another candidate"
    python3 tools/tracker.py due

Run any command with --help for its options.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import datetime as dt
import json
import os
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

Row = dict[str, str]

ROOT = Path(__file__).resolve().parent.parent

# fmt: off
APP_FIELDS = [
    "id", "company", "role", "url", "source", "channel",
    "location", "work_mode", "contract", "salary", "score", "cv_version",
    "stage", "outcome", "reason",
    "found_date", "applied_date", "response_date", "closed_date", "last_touch",
    "follow_ups", "next_action", "next_action_date", "contact", "notes",
]
EVENT_FIELDS = ["date", "id", "event", "detail"]
OUTREACH_FIELDS = [
    "date", "app_id", "company", "person", "person_role", "platform",
    "kind", "replied_date", "result", "notes",
]
# fmt: on

# The pipeline only moves forward. `stage` is the furthest point reached.
STAGES = ["found", "shortlisted", "applied", "screening", "interview", "final", "offer", "accepted"]
# `outcome` says how it ended. Everything still alive is "open".
OUTCOMES = ["open", "rejected", "ghosted", "withdrawn", "declined", "closed", "skipped", "accepted"]
# How the application went in. The report compares these to show what works.
CHANNELS = ["easy-apply", "platform", "company-site", "email", "referral", "outreach", "inbound", "agency"]
OUTREACH_KINDS = ["connect-note", "message", "email", "referral-ask", "follow-up", "thank-you"]

FOLLOW_UP_DAYS = 7  # silent this long after applying: one polite follow-up
SECOND_FOLLOW_UP_DAYS = 14  # earliest day for the second and last nudge
GHOST_DAYS = 30  # silent this long after the last touch: close as ghosted
BACKUPS_KEPT = 30

EXIT_DUPLICATE = 3

TRACKING_PARAMS = re.compile(
    r"^(utm_.*|ref|refid|ref_src|trk|trkinfo|trackingid|source|src|gclid|fbclid|mc_cid|mc_eid|"
    r"lever-source.*|gh_src|origin|originalsubdomain|position|pagenum|ebp|sid|eid)$",
    re.IGNORECASE,
)
# Legal forms that do not help tell two employers apart: "Acme GmbH" and "ACME, Inc." are one company.
# fmt: off
COMPANY_SUFFIXES = frozenset({
    "inc", "llc", "ltd", "limited", "gmbh", "ag", "sa", "bv", "nv", "plc", "corp", "corporation",
    "co", "company", "srl", "sas", "oy", "ab", "as", "pty", "lda", "unipessoal",
    "group", "holding", "holdings", "sp", "z", "oo",
})
# fmt: on
LINKEDIN_JOB_ID = re.compile(r"linkedin\.com/.*?(?:jobs/view/|currentJobId=)(\d+)")
LOOKS_LIKE_LINK = re.compile(r"https?://|\.\w{2,}/")
WORD = re.compile(r"[\w+#]+")  # letters and digits of any alphabet, plus "+" and "#" for C++ and C#
NOT_A_LETTER_OR_DIGIT = re.compile(r"[\W_]+")
ROLE_SIMILARITY = 0.75

DUE_TITLES = {
    "overdue": "Planned steps that are due",
    "no_next_step": "In progress but nobody knows what happens next",
    "to_apply": "Shortlisted, waiting to be applied to",
    "follow_up": "Follow-ups to send",
    "ghost": "Silent too long: close them",
}


# ---------- dates and paths ----------


def today() -> str:
    """Today's date. JOBSEARCH_TODAY overrides it so tests and demos are repeatable."""
    return os.environ.get("JOBSEARCH_TODAY") or dt.date.today().isoformat()


def parse_date(value: str) -> dt.date | None:
    """Read YYYY-MM-DD. A leading "~" marks an approximate date and is accepted."""
    text = (value or "").strip().lstrip("~")
    try:
        return dt.date.fromisoformat(text[:10])
    except ValueError:
        return None


def valid_date(value: str) -> str:
    if parse_date(value) is None:
        raise argparse.ArgumentTypeError(f"not a date (use YYYY-MM-DD): {value!r}")
    return value


def days_since(value: str) -> int | None:
    then, now = parse_date(value), parse_date(today())
    return (now - then).days if then and now else None


def data_dir(args: argparse.Namespace) -> Path:
    """The tracker folder: --data, then $JOBSEARCH_DATA, then my/tracker."""
    chosen = getattr(args, "data", None) or os.environ.get("JOBSEARCH_DATA")
    return Path(chosen).expanduser().resolve() if chosen else ROOT / "my" / "tracker"


def use_utf8_output() -> None:
    """Make printing non-ASCII text safe on consoles with a legacy encoding."""
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, ValueError):
            stream.reconfigure(encoding="utf-8")


# ---------- reading and writing ----------


def read_csv(path: Path, fields: list[str]) -> list[Row]:
    """Read a CSV into rows that always have every expected field."""
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8-sig") as file:
        return [{field: (line.get(field) or "").strip() for field in fields} for line in csv.DictReader(file)]


def write_csv(path: Path, fields: list[str], rows: list[Row], backup: bool = True) -> None:
    """Replace the file in one step, keeping a copy of the previous version."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if backup and path.exists():
        backups = path.parent / ".backups"
        backups.mkdir(exist_ok=True)
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        shutil.copy2(path, backups / f"{path.stem}-{stamp}.csv")
        for stale in sorted(backups.glob(f"{path.stem}-*.csv"))[:-BACKUPS_KEPT]:
            stale.unlink()
    temporary = path.with_suffix(path.suffix + ".tmp")
    with open(temporary, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    os.replace(temporary, path)


def load_apps(folder: Path) -> list[Row]:
    return read_csv(folder / "applications.csv", APP_FIELDS)


def save_apps(folder: Path, rows: list[Row]) -> None:
    write_csv(folder / "applications.csv", APP_FIELDS, rows)


def log_event(folder: Path, app_id: str, event: str, detail: str = "", date: str | None = None) -> None:
    """Append one line to the history. The history is never rewritten."""
    path = folder / "events.csv"
    is_new = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        if is_new:
            writer.writerow(EVENT_FIELDS)
        writer.writerow([date or today(), app_id, event, detail])


# ---------- recognising the same vacancy ----------


def normalize_url(url: str) -> str:
    """Reduce a job link to a comparable form: no tracking, no www, no trailing slash."""
    url = (url or "").strip()
    if not url:
        return ""
    linkedin = LINKEDIN_JOB_ID.search(url)
    if linkedin:
        return "linkedin:" + linkedin.group(1)
    if "://" not in url:
        url = "https://" + url
    parts = urlsplit(url)
    host = parts.netloc.lower().removeprefix("www.")
    path = re.sub(r"/+$", "", parts.path)
    path = re.sub(r"/(apply|application)$", "", path, flags=re.IGNORECASE)
    kept = sorted((key.lower(), value) for key, value in parse_qsl(parts.query) if not TRACKING_PARAMS.match(key))
    query = "&".join(f"{key}={value}" for key, value in kept)
    return f"{host}{path}?{query}" if query else f"{host}{path}"


def normalize_company(name: str) -> str:
    """Lower case, without punctuation and legal suffixes: "ACME, Inc." becomes "acme"."""
    text = (name or "").lower().replace(".", "")
    parts = NOT_A_LETTER_OR_DIGIT.sub(" ", text).split()
    distinctive = [part for part in parts if part not in COMPANY_SUFFIXES]
    return " ".join(distinctive or parts)


def words(text: str) -> set[str]:
    return set(WORD.findall((text or "").lower()))


def similar_role(first: str, second: str) -> bool:
    """True when two titles share most of their words, in any order."""
    a, b = words(first), words(second)
    if not a or not b:
        return False
    return len(a & b) / len(a | b) >= ROLE_SIMILARITY


def find_duplicates(rows: list[Row], company: str, role: str, url: str) -> tuple[list[Row], list[Row]]:
    """Return (rows with the same link, rows with the same company and a near-identical title)."""
    link, employer = normalize_url(url), normalize_company(company)
    same_link, same_job = [], []
    for row in rows:
        if link and normalize_url(row["url"]) == link:
            same_link.append(row)
        elif employer and normalize_company(row["company"]) == employer and similar_role(row["role"], role):
            same_job.append(row)
    return same_link, same_job


# ---------- rows ----------


def blank_row() -> Row:
    return dict.fromkeys(APP_FIELDS, "")


def next_id(rows: list[Row]) -> str:
    numbers = [int(match.group(1)) for row in rows if (match := re.fullmatch(r"A(\d+)", row["id"]))]
    return f"A{max(numbers, default=0) + 1:03d}"


def find_row(rows: list[Row], app_id: str) -> Row:
    for row in rows:
        if row["id"].lower() == app_id.lower():
            return row
    sys.exit(f"No application with id {app_id}. Run `list` or `check <text>` to find it.")


def stage_index(row: Row) -> int:
    """Position in the pipeline. An empty or unknown stage counts as "found"."""
    return STAGES.index(row["stage"]) if row["stage"] in STAGES else 0


def is_open(row: Row) -> bool:
    return row["outcome"] in ("", "open")


def status(row: Row) -> str:
    """One word for an open row, "rejected (at interview)" for a closed one."""
    if is_open(row):
        return row["stage"]
    if row["outcome"] == row["stage"]:
        return row["outcome"]
    return f"{row['outcome']} (at {row['stage']})"


def summary_line(row: Row) -> str:
    when = row["applied_date"] or row["found_date"]
    origin = "/".join(part for part in (row["source"], row["channel"]) if part)
    upcoming = f"  -> {row['next_action']} {row['next_action_date']}".rstrip() if row["next_action"] else ""
    return f"{row['id']}  {status(row):<24} {when:<11} {row['company']} — {row['role']}  [{origin}]{upcoming}"


def append_note(row: Row, text: str | None) -> None:
    if text:
        row["notes"] = f"{row['notes']}; {text}" if row["notes"] else text


def set_next_action(row: Row, action: str, date: str | None) -> None:
    row["next_action"], row["next_action_date"] = action, date or ""


# ---------- what needs action ----------


def due_items(
    rows: list[Row], follow_up_days: int = FOLLOW_UP_DAYS, ghost_days: int = GHOST_DAYS
) -> dict[str, list[tuple[Row, str]]]:
    """Everything that needs a person or the agent today, grouped by kind, each with the reason."""
    due: dict[str, list[tuple[Row, str]]] = {kind: [] for kind in DUE_TITLES}
    now = parse_date(today())
    for row in rows:
        if not is_open(row):
            continue
        planned = parse_date(row["next_action_date"])
        if row["next_action"] and planned and planned <= now:
            due["overdue"].append((row, f"{row['next_action']} (due {row['next_action_date']})"))
        elif row["stage"] == "shortlisted":
            age = days_since(row["found_date"])
            waited = "?" if age is None else age
            due["to_apply"].append((row, f"shortlisted {waited} days ago, not applied yet"))
        elif row["stage"] == "applied":
            kind_and_reason = _silence_action(row, follow_up_days, ghost_days)
            if kind_and_reason:
                kind, reason = kind_and_reason
                due[kind].append((row, reason))
        elif stage_index(row) > STAGES.index("applied") and not row["next_action"]:
            due["no_next_step"].append((row, f"in '{row['stage']}' with no next step written down"))
    return due


def _silence_action(row: Row, follow_up_days: int, ghost_days: int) -> tuple[str, str] | None:
    """For an unanswered application: follow up, close as ghosted, or keep waiting (None)."""
    since_applied = days_since(row["applied_date"])
    silent = days_since(row["last_touch"] or row["applied_date"])
    if since_applied is None or silent is None:
        return None
    follow_ups = int(row["follow_ups"] or 0)
    if silent >= ghost_days:
        return "ghost", f"silent {silent} days: close as ghosted"
    if follow_ups == 0 and since_applied >= follow_up_days:
        return "follow_up", f"no reply for {since_applied} days: send one follow-up"
    if follow_ups == 1 and silent >= follow_up_days and since_applied >= SECOND_FOLLOW_UP_DAYS:
        return "follow_up", f"no reply {silent} days after the first follow-up: last nudge, then let it go"
    return None


# ---------- commands ----------


def cmd_init(args: argparse.Namespace) -> None:
    folder = data_dir(args)
    created = []
    files = (("applications.csv", APP_FIELDS), ("events.csv", EVENT_FIELDS), ("outreach.csv", OUTREACH_FIELDS))
    for name, fields in files:
        if not (folder / name).exists():
            write_csv(folder / name, fields, [], backup=False)
            created.append(name)
    detail = f"created: {', '.join(created)}" if created else "already existed, nothing changed"
    print(f"Tracker ready in {folder} ({detail})")


def refuse_duplicates(found: list[Row], heading: str, hint: str = "") -> None:
    print(heading)
    for row in found:
        print("  " + summary_line(row))
    if hint:
        print(hint)
    sys.exit(EXIT_DUPLICATE)


def cmd_add(args: argparse.Namespace) -> None:
    folder = data_dir(args)
    rows = load_apps(folder)
    same_link, same_job = find_duplicates(rows, args.company, args.role, args.url)
    if (same_link or same_job) and not args.force:
        heading = "Already in the tracker" if same_link else "Looks like one already in the tracker"
        refuse_duplicates(
            same_link + same_job,
            f"{heading}, nothing added:",
            "If this really is a different vacancy, repeat the command with --force.",
        )
    row = blank_row()
    row.update(
        id=next_id(rows),
        company=args.company,
        role=args.role,
        url=args.url,
        source=args.source,
        channel=args.channel or "",
        location=args.location or "",
        work_mode=args.work_mode or "",
        contract=args.contract or "",
        salary=args.salary or "",
        score=args.score or "",
        cv_version=args.cv or "",
        stage=args.stage,
        outcome="open",
        found_date=args.date or today(),
        follow_ups="0",
        contact=args.contact or "",
        notes=args.notes or "",
    )
    rows.append(row)
    save_apps(folder, rows)
    log_event(folder, row["id"], "add", args.stage, row["found_date"])
    print(f"Added {summary_line(row)}")


def cmd_skip(args: argparse.Namespace) -> None:
    """Record a vacancy that was looked at and turned down, so it is never evaluated twice."""
    folder = data_dir(args)
    rows = load_apps(folder)
    same_link, _ = find_duplicates(rows, args.company, args.role, args.url)
    if same_link and not args.force:
        refuse_duplicates(same_link, "Already in the tracker, nothing added:")
    day = args.date or today()
    row = blank_row()
    row.update(
        id=next_id(rows),
        company=args.company,
        role=args.role,
        url=args.url,
        source=args.source,
        location=args.location or "",
        stage="found",
        outcome="skipped",
        reason=args.reason,
        found_date=day,
        closed_date=day,
        follow_ups="0",
        notes=args.notes or "",
    )
    rows.append(row)
    save_apps(folder, rows)
    log_event(folder, row["id"], "skip", args.reason, day)
    print(f"Skipped {row['id']}  {row['company']} — {row['role']}  ({args.reason})")


def cmd_check(args: argparse.Namespace) -> None:
    rows = load_apps(data_dir(args))
    query = " ".join(args.query)
    if LOOKS_LIKE_LINK.search(query):
        link = normalize_url(query)
        matches = [row for row in rows if normalize_url(row["url"]) == link]
    else:
        wanted = words(query)
        matches = [row for row in rows if wanted and wanted <= words(f"{row['company']} {row['role']}")]
    if not matches:
        print("Not in the tracker. Still check the platform itself for an 'already applied' mark.")
        return
    for row in matches:
        print(summary_line(row))


def cmd_apply(args: argparse.Namespace) -> None:
    folder = data_dir(args)
    rows = load_apps(folder)
    row = find_row(rows, args.id)
    day = args.date or today()
    if stage_index(row) < STAGES.index("applied"):
        row["stage"] = "applied"
    row["outcome"] = "open"
    row["applied_date"] = row["applied_date"] or day
    row["last_touch"] = day
    for field, value in (("channel", args.channel), ("cv_version", args.cv), ("contact", args.contact)):
        if value:
            row[field] = value
    append_note(row, args.note)
    if args.next:
        set_next_action(row, args.next, args.next_date)
    save_apps(folder, rows)
    log_event(folder, row["id"], "apply", row["channel"], day)
    print(f"Applied  {summary_line(row)}")
    if not row["channel"]:
        print(f"Tip: set --channel ({', '.join(CHANNELS)}). Without it the report cannot tell you which channel works.")


def cmd_stage(args: argparse.Namespace) -> None:
    folder = data_dir(args)
    rows = load_apps(folder)
    row = find_row(rows, args.id)
    day = args.date or today()
    reached = row["stage"] or "found"
    if STAGES.index(args.stage) < STAGES.index(reached) and not args.force:
        sys.exit(
            f"{row['id']} already reached '{reached}'. The stage only moves forward; use --force to correct a mistake."
        )
    row["stage"] = args.stage
    row["last_touch"] = day
    if args.stage == "accepted":
        row["outcome"], row["closed_date"] = "accepted", day
        set_next_action(row, "", None)
    else:
        row["outcome"], row["closed_date"] = "open", ""
    if STAGES.index(args.stage) > STAGES.index("applied"):
        row["applied_date"] = row["applied_date"] or day
        row["response_date"] = row["response_date"] or day
    append_note(row, args.note)
    if args.next is not None:
        set_next_action(row, args.next, args.next_date)
    save_apps(folder, rows)
    log_event(folder, row["id"], f"stage:{args.stage}", args.note or "", day)
    print(f"Moved    {summary_line(row)}")


def cmd_close(args: argparse.Namespace) -> None:
    folder = data_dir(args)
    rows = load_apps(folder)
    row = find_row(rows, args.id)
    day = args.date or today()
    row["outcome"], row["closed_date"] = args.outcome, day
    if args.reason:
        row["reason"] = args.reason
    if args.outcome in ("rejected", "declined") and row["applied_date"]:
        row["response_date"] = row["response_date"] or day
    set_next_action(row, "", None)
    append_note(row, args.note)
    save_apps(folder, rows)
    log_event(folder, row["id"], f"outcome:{args.outcome}", args.reason or "", day)
    print(f"Closed   {summary_line(row)}")


def cmd_followup(args: argparse.Namespace) -> None:
    folder = data_dir(args)
    rows = load_apps(folder)
    row = find_row(rows, args.id)
    day = args.date or today()
    row["follow_ups"] = str(int(row["follow_ups"] or 0) + 1)
    row["last_touch"] = day
    append_note(row, args.note)
    save_apps(folder, rows)
    log_event(folder, row["id"], "followup", args.note or "", day)
    print(f"Follow-up #{row['follow_ups']} logged for {row['id']} {row['company']}")


def cmd_next(args: argparse.Namespace) -> None:
    folder = data_dir(args)
    rows = load_apps(folder)
    row = find_row(rows, args.id)
    set_next_action(row, args.action, args.date)
    save_apps(folder, rows)
    print(f"Next     {summary_line(row)}")


def check_field(field: str, value: str) -> None:
    """Stop with a clear message if `field=value` would corrupt the tracker."""
    if field not in APP_FIELDS or field == "id":
        sys.exit(f"Unknown field {field!r}. Fields: {', '.join(APP_FIELDS[1:])}")
    if field == "stage" and value not in STAGES:
        sys.exit(f"stage must be one of: {', '.join(STAGES)}")
    if field == "outcome" and value not in OUTCOMES:
        sys.exit(f"outcome must be one of: {', '.join(OUTCOMES)}")
    if field.endswith("_date") and value and parse_date(value) is None:
        sys.exit(f"{field} must be YYYY-MM-DD")


def cmd_set(args: argparse.Namespace) -> None:
    folder = data_dir(args)
    rows = load_apps(folder)
    row = find_row(rows, args.id)
    for pair in args.pairs:
        if "=" not in pair:
            sys.exit(f"Use field=value, got {pair!r}")
        field, value = pair.split("=", 1)
        check_field(field, value)
        row[field] = value
    save_apps(folder, rows)
    log_event(folder, row["id"], "edit", " ".join(args.pairs))
    print(f"Updated  {summary_line(row)}")


def cmd_note(args: argparse.Namespace) -> None:
    folder = data_dir(args)
    rows = load_apps(folder)
    row = find_row(rows, args.id)
    append_note(row, args.text)
    save_apps(folder, rows)
    log_event(folder, row["id"], "note", args.text)
    print(f"Noted on {row['id']} {row['company']}")


def cmd_show(args: argparse.Namespace) -> None:
    folder = data_dir(args)
    row = find_row(load_apps(folder), args.id)
    if args.json:
        print(json.dumps(row, ensure_ascii=False, indent=2))
        return
    for field in APP_FIELDS:
        if row[field]:
            print(f"{field:<17}{row[field]}")
    history = [event for event in read_csv(folder / "events.csv", EVENT_FIELDS) if event["id"] == row["id"]]
    if history:
        print("history")
        for event in history:
            print(f"  {event['date']}  {event['event']}  {event['detail']}".rstrip())


def matches_filters(row: Row, args: argparse.Namespace) -> bool:
    if args.stage and row["stage"] != args.stage:
        return False
    if args.outcome and (row["outcome"] or "open") != args.outcome:
        return False
    if args.source and args.source.lower() not in row["source"].lower():
        return False
    if args.query and not words(args.query) <= words(" ".join(row.values())):
        return False
    return not args.active or (is_open(row) and stage_index(row) >= STAGES.index("applied"))


def cmd_list(args: argparse.Namespace) -> None:
    rows = load_apps(data_dir(args))
    selected = [row for row in rows if matches_filters(row, args)]
    if args.json:
        print(json.dumps(selected, ensure_ascii=False, indent=2))
        return
    for row in selected:
        print(summary_line(row))
    print(f"{len(selected)} of {len(rows)} rows")


def cmd_due(args: argparse.Namespace) -> None:
    due = due_items(load_apps(data_dir(args)), args.follow_up_days, args.ghost_days)
    if args.json:
        as_json = {
            kind: [{"id": row["id"], "company": row["company"], "role": row["role"], "why": why} for row, why in items]
            for kind, items in due.items()
        }
        print(json.dumps(as_json, ensure_ascii=False, indent=2))
        return
    total = 0
    for kind, title in DUE_TITLES.items():
        if not due[kind]:
            continue
        total += len(due[kind])
        print(f"\n{title} ({len(due[kind])})")
        for row, why in due[kind]:
            print(f"  {row['id']}  {row['company']} — {row['role']}: {why}")
    print(f"\n{total} item(s) need attention." if total else "\nNothing is due today.")


def contact_add(folder: Path, messages: list[Row], args: argparse.Namespace) -> None:
    if not (args.company and args.person and args.kind):
        sys.exit("contact add needs --company, --person and --kind")
    day = args.date or today()
    messages.append(
        {
            "date": day,
            "app_id": args.app or "",
            "company": args.company,
            "person": args.person,
            "person_role": args.person_role or "",
            "platform": args.platform or "",
            "kind": args.kind,
            "replied_date": "",
            "result": "",
            "notes": args.notes or "",
        }
    )
    write_csv(folder / "outreach.csv", OUTREACH_FIELDS, messages)
    if args.app:
        log_event(folder, args.app, "outreach", f"{args.kind} to {args.person}", day)
    print(f"Outreach logged: {args.kind} to {args.person} at {args.company}")


def contact_reply(folder: Path, messages: list[Row], args: argparse.Namespace) -> None:
    if not args.person:
        sys.exit("contact reply needs --person")
    name = args.person.lower()
    unanswered = [message for message in messages if name in message["person"].lower() and not message["replied_date"]]
    if not unanswered:
        sys.exit(f"No unanswered outreach to {args.person!r} found.")
    latest = unanswered[-1]
    latest["replied_date"] = args.date or today()
    latest["result"] = args.result or "replied"
    write_csv(folder / "outreach.csv", OUTREACH_FIELDS, messages)
    print(f"Reply logged: {latest['person']} at {latest['company']} ({latest['result']})")


def contact_list(messages: list[Row]) -> None:
    for message in messages:
        replied = message["replied_date"]
        outcome = f"replied {replied}: {message['result']}" if replied else "no reply yet"
        who = f"{message['person']} ({message['person_role']}) at {message['company']}"
        print(f"{message['date']}  {message['kind']:<13} {who}  [{outcome}]")
    answered = sum(bool(message["replied_date"]) for message in messages)
    print(f"{len(messages)} messages, {answered} answered")


def cmd_contact(args: argparse.Namespace) -> None:
    folder = data_dir(args)
    messages = read_csv(folder / "outreach.csv", OUTREACH_FIELDS)
    if args.action == "add":
        contact_add(folder, messages, args)
    elif args.action == "reply":
        contact_reply(folder, messages, args)
    else:
        contact_list(messages)


# ---------- command line ----------


def add_vacancy_options(command: argparse.ArgumentParser) -> None:
    """Options shared by `add` and `skip`."""
    command.add_argument("--company", required=True)
    command.add_argument("--role", required=True)
    command.add_argument("--url", default="")
    command.add_argument("--source", required=True, help="where it was found: a platform, a site, a person")
    command.add_argument("--location")
    command.add_argument("--notes")
    command.add_argument("--date", type=valid_date, help="when it was found (default: today)")
    command.add_argument("--force", action="store_true", help="add even if it looks like a duplicate")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Job application tracker (CSV, no dependencies).")
    parser.add_argument("--data", help="tracker folder (default: my/tracker, or $JOBSEARCH_DATA)")
    commands = parser.add_subparsers(dest="cmd", required=True)

    commands.add_parser("init", help="create the tracker files").set_defaults(run=cmd_init)

    add = commands.add_parser("add", help="add a vacancy worth tracking")
    add_vacancy_options(add)
    add.add_argument("--channel", choices=CHANNELS)
    add.add_argument("--work-mode", help="remote, hybrid, on-site (add days if hybrid)")
    add.add_argument("--contract", help="employment, contract, freelance...")
    add.add_argument("--salary")
    add.add_argument("--score", help="fit score 1-5")
    add.add_argument("--cv", help="which CV version fits")
    add.add_argument("--contact")
    add.add_argument("--stage", choices=STAGES[:2], default="shortlisted")
    add.set_defaults(run=cmd_add)

    skip = commands.add_parser("skip", help="record a vacancy you decided not to apply to, with the reason")
    add_vacancy_options(skip)
    skip.add_argument("--reason", required=True, help="short and consistent: 'location: US only', 'on-site'")
    skip.set_defaults(run=cmd_skip)

    check = commands.add_parser("check", help="is this vacancy or company already in the tracker?")
    check.add_argument("query", nargs="+", help="a link, or words from the company and role")
    check.set_defaults(run=cmd_check)

    apply_ = commands.add_parser("apply", help="mark as applied (only after the confirmation was seen)")
    apply_.add_argument("id")
    apply_.add_argument("--channel", choices=CHANNELS)
    apply_.add_argument("--cv")
    apply_.add_argument("--contact")
    apply_.add_argument("--note")
    apply_.add_argument("--next", help="next step, for example 'follow up'")
    apply_.add_argument("--next-date", type=valid_date)
    apply_.add_argument("--date", type=valid_date)
    apply_.set_defaults(run=cmd_apply)

    stage = commands.add_parser("stage", help="move forward: screening, interview, final, offer, accepted")
    stage.add_argument("id")
    stage.add_argument("stage", choices=STAGES)
    stage.add_argument("--note")
    stage.add_argument("--next")
    stage.add_argument("--next-date", type=valid_date)
    stage.add_argument("--date", type=valid_date)
    stage.add_argument("--force", action="store_true", help="allow moving backwards to fix a mistake")
    stage.set_defaults(run=cmd_stage)

    close = commands.add_parser("close", help="end it: rejected, ghosted, withdrawn, declined, closed, skipped")
    close.add_argument("id")
    close.add_argument("outcome", choices=[outcome for outcome in OUTCOMES if outcome not in ("open", "accepted")])
    close.add_argument("--reason")
    close.add_argument("--note")
    close.add_argument("--date", type=valid_date)
    close.set_defaults(run=cmd_close)

    followup = commands.add_parser("followup", help="log a follow-up message you sent")
    followup.add_argument("id")
    followup.add_argument("--note")
    followup.add_argument("--date", type=valid_date)
    followup.set_defaults(run=cmd_followup)

    next_ = commands.add_parser("next", help="write down the next step and its date")
    next_.add_argument("id")
    next_.add_argument("action")
    next_.add_argument("--date", type=valid_date)
    next_.set_defaults(run=cmd_next)

    set_ = commands.add_parser("set", help="edit any field: set A001 salary='60k EUR' location=Remote")
    set_.add_argument("id")
    set_.add_argument("pairs", nargs="+", metavar="field=value")
    set_.set_defaults(run=cmd_set)

    note = commands.add_parser("note", help="append a note")
    note.add_argument("id")
    note.add_argument("text")
    note.set_defaults(run=cmd_note)

    show = commands.add_parser("show", help="everything about one application, with history")
    show.add_argument("id")
    show.add_argument("--json", action="store_true")
    show.set_defaults(run=cmd_show)

    list_ = commands.add_parser("list", help="list applications")
    list_.add_argument("--stage", choices=STAGES)
    list_.add_argument("--outcome", choices=OUTCOMES)
    list_.add_argument("--source")
    list_.add_argument("--query", help="words that must all appear in the row")
    list_.add_argument("--active", action="store_true", help="only applied and still open")
    list_.add_argument("--json", action="store_true")
    list_.set_defaults(run=cmd_list)

    due = commands.add_parser("due", help="what needs action today")
    due.add_argument("--follow-up-days", type=int, default=FOLLOW_UP_DAYS)
    due.add_argument("--ghost-days", type=int, default=GHOST_DAYS)
    due.add_argument("--json", action="store_true")
    due.set_defaults(run=cmd_due)

    contact = commands.add_parser("contact", help="log messages to people: contact add|reply|list")
    contact.add_argument("action", choices=["add", "reply", "list"])
    contact.add_argument("--app", help="application id this message belongs to")
    contact.add_argument("--company")
    contact.add_argument("--person")
    contact.add_argument("--person-role")
    contact.add_argument("--platform")
    contact.add_argument("--kind", choices=OUTREACH_KINDS)
    contact.add_argument("--result", help="for reply: referral, call, no-role, declined...")
    contact.add_argument("--notes")
    contact.add_argument("--date", type=valid_date)
    contact.set_defaults(run=cmd_contact)
    return parser


def main(argv: list[str] | None = None) -> None:
    use_utf8_output()
    args = build_parser().parse_args(argv)
    if args.cmd != "init" and not (data_dir(args) / "applications.csv").exists():
        sys.exit(f"No tracker in {data_dir(args)}. Run: python3 tools/tracker.py init")
    args.run(args)


if __name__ == "__main__":
    main()
