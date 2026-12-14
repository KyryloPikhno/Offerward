#!/usr/bin/env python3
"""Search metrics and diagnosis for Offerward. Standard library only.

Reads the tracker (my/tracker/*.csv) and answers four questions:

    1. Where does the search stand?         summary and funnel
    2. Which channel actually works?        by channel, source, CV version, score
    3. What needs attention?                silence, follow-ups, open pipeline
    4. What should change next week?        diagnosis with the reasoning shown

    python3 tools/metrics.py                    Markdown report to the screen
    python3 tools/metrics.py --brief            a few lines for a session start
    python3 tools/metrics.py --html my/reports/dashboard.html
    python3 tools/metrics.py --json             raw numbers for another program
    python3 tools/metrics.py --since 2026-01-01 --weekly-target 20

The benchmarks quoted in the diagnosis come from reference/benchmarks.md.
They describe other people's hiring funnels, mostly US tech companies, so
read them as a rough scale and never as a promise.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import statistics
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tracker as T  # noqa: E402

Row = dict[str, str]
Report = dict

APPLIED = T.STAGES.index("applied")
SCREENING = T.STAGES.index("screening")
INTERVIEW = T.STAGES.index("interview")
FINAL = T.STAGES.index("final")
OFFER = T.STAGES.index("offer")

# Ashby, 38M+ applications, 2021-2024: share of applicants who reach an interview.
BENCH_COLD = 3
BENCH_REFERRAL = 40

MIN_SAMPLE = 20  # below this many applications, rates are noise
WARM_CHANNELS = {"referral", "outreach", "inbound"}
WEEKS_SHOWN = 8
SILENCE_BUCKETS = (("0–7 days", 7), ("8–14 days", 14), ("15–30 days", 30), ("over 30 days", None))
GROUP_COLUMNS = ["", "Applied", "Any reply", "Conversation", "Interview", "Offer"]
NOT_SET = "(not set)"


# ---------- small helpers ----------


def percent(part: int, whole: int) -> str:
    return f"{round(100 * part / whole)}%" if whole else "–"


def rate(part: int, whole: int) -> float:
    return 100 * part / whole if whole else 0.0


def is_applied(row: Row) -> bool:
    return row["outcome"] != "skipped" and (T.stage_index(row) >= APPLIED or bool(row["applied_date"]))


def has_reply(row: Row) -> bool:
    return bool(row["response_date"]) or T.stage_index(row) > APPLIED or row["outcome"] in ("rejected", "declined")


def reached(rows: Iterable[Row], stage: int) -> int:
    return sum(T.stage_index(row) >= stage for row in rows)


def week_start(day: dt.date) -> dt.date:
    return day - dt.timedelta(days=day.weekday())


def score_band(row: Row) -> str:
    try:
        score = float(row["score"].replace(",", "."))
    except ValueError:
        return ""
    if score >= 4:
        return "4–5 (strong fit)"
    return "3 (maybe)" if score >= 3 else "1–2 (weak fit)"


# ---------- the numbers ----------


def group_table(apps: list[Row], key: Callable[[Row], str]) -> list[dict]:
    """Applications split by `key`, each group with its own small funnel."""
    groups: dict[str, list[Row]] = defaultdict(list)
    for row in apps:
        groups[key(row) or NOT_SET].append(row)
    table = [
        {
            "name": name,
            "applied": len(rows),
            "replied": sum(has_reply(row) for row in rows),
            "talks": reached(rows, SCREENING),
            "interviews": reached(rows, INTERVIEW),
            "offers": reached(rows, OFFER),
        }
        for name, rows in groups.items()
    ]
    return sorted(table, key=lambda group: (-group["applied"], group["name"]))


def build_funnel(rows: list[Row], apps: list[Row]) -> list[tuple[str, int]]:
    return [
        ("Looked at", len(rows)),
        ("Applied", len(apps)),
        ("Got any reply", sum(has_reply(row) for row in apps)),
        ("Talked to a person", reached(apps, SCREENING)),
        ("Interview", reached(apps, INTERVIEW)),
        ("Final round", reached(apps, FINAL)),
        ("Offer", reached(apps, OFFER)),
        ("Accepted", sum(row["stage"] == "accepted" for row in apps)),
    ]


def build_timing(apps: list[Row]) -> dict:
    """Days from applying to the first reply, and to a rejection without an interview."""
    to_reply, to_rejection = [], []
    for row in apps:
        applied, replied = T.parse_date(row["applied_date"]), T.parse_date(row["response_date"])
        if not (applied and replied) or replied < applied:
            continue
        days = (replied - applied).days
        to_reply.append(days)
        if row["outcome"] == "rejected" and T.stage_index(row) == APPLIED:
            to_rejection.append(days)
    return {
        "median_days_to_reply": statistics.median(to_reply) if to_reply else None,
        "median_days_to_rejection": statistics.median(to_rejection) if to_rejection else None,
        "replies_with_dates": len(to_reply),
    }


def build_silence(open_apps: list[Row], today: dt.date) -> dict[str, int]:
    """Open applications nobody has answered, by how long ago they were sent."""
    buckets = {label: 0 for label, _ in SILENCE_BUCKETS}
    for row in open_apps:
        applied = T.parse_date(row["applied_date"])
        if T.stage_index(row) != APPLIED or row["response_date"] or not applied:
            continue
        age = (today - applied).days
        label = next(label for label, limit in SILENCE_BUCKETS if limit is None or age <= limit)
        buckets[label] += 1
    return buckets


def build_weekly(apps: list[Row], events: list[Row], outreach: list[Row], today: dt.date) -> list[dict]:
    this_week = week_start(today)
    weeks = [this_week - dt.timedelta(weeks=back) for back in range(WEEKS_SHOWN - 1, -1, -1)]
    counts = {week: {"applied": 0, "talks": 0, "follow_ups": 0, "outreach": 0} for week in weeks}

    def bump(date_text: str, column: str) -> None:
        day = T.parse_date(date_text)
        if day and week_start(day) in counts:
            counts[week_start(day)][column] += 1

    for row in apps:
        bump(row["applied_date"], "applied")
    for event in events:
        if event["event"] in ("stage:screening", "stage:interview", "stage:final"):
            bump(event["date"], "talks")
        elif event["event"] == "followup":
            bump(event["date"], "follow_ups")
    for message in outreach:
        bump(message["date"], "outreach")
    return [{"week": week.isoformat(), **values} for week, values in counts.items()]


def build_pipeline(open_apps: list[Row]) -> list[dict]:
    """Everything past the application and still alive, furthest stage first."""
    live = [row for row in open_apps if T.stage_index(row) > APPLIED]
    return [
        {
            "id": row["id"],
            "company": row["company"],
            "role": row["role"],
            "stage": row["stage"],
            "next": f"{row['next_action']} {row['next_action_date']}".strip(),
        }
        for row in sorted(live, key=T.stage_index, reverse=True)
    ]


def data_gaps(rows: list[Row], apps: list[Row]) -> list[str]:
    """Holes in the tracker that make the report less trustworthy."""
    gaps = []
    no_channel = sum(not row["channel"] for row in apps)
    no_date = sum(not T.parse_date(row["applied_date"]) for row in apps)
    no_reason = sum(row["outcome"] == "skipped" and not row["reason"] for row in rows)
    if no_channel:
        gaps.append(f"{no_channel} application(s) have no channel, so the channel comparison is incomplete.")
    if no_date:
        gaps.append(f"{no_date} application(s) have no exact applied date, so timing and weekly numbers skip them.")
    if no_reason:
        gaps.append(f"{no_reason} skipped vacancy(ies) have no reason.")
    return gaps


def compute(data: Path, since: str | None, weekly_target: int | None) -> Report:
    """Read the tracker in `data` and return every number the report shows."""
    today = T.parse_date(T.today())
    start = T.parse_date(since) if since else None

    def in_range(date_text: str) -> bool:
        day = T.parse_date(date_text)
        return start is None or (day is not None and day >= start)

    rows = [row for row in T.load_apps(data) if in_range(row["applied_date"] or row["found_date"])]
    events = [row for row in T.read_csv(data / "events.csv", T.EVENT_FIELDS) if in_range(row["date"])]
    outreach = [row for row in T.read_csv(data / "outreach.csv", T.OUTREACH_FIELDS) if in_range(row["date"])]

    apps = [row for row in rows if is_applied(row)]
    skipped = [row for row in rows if row["outcome"] == "skipped"]
    open_apps = [row for row in apps if T.is_open(row)]
    cold = [row for row in apps if row["channel"] not in WARM_CHANNELS]
    warm = [row for row in apps if row["channel"] in WARM_CHANNELS]

    applied_days = [day for row in apps if (day := T.parse_date(row["applied_date"]))]
    first_day = min(applied_days) if applied_days else None
    days_searching = (today - first_day).days + 1 if first_day else 0
    per_week = round(len(apps) / (days_searching / 7), 1) if days_searching >= 7 else len(apps)
    funnel = build_funnel(rows, apps)

    report: Report = {
        "date": today.isoformat(),
        "since": since or (first_day.isoformat() if first_day else ""),
        "days_searching": days_searching,
        "totals": {
            "looked_at": len(rows),
            "applied": len(apps),
            "skipped": len(skipped),
            "open": len(open_apps),
            "in_process": sum(T.stage_index(row) > APPLIED for row in open_apps),
            "rejected": sum(row["outcome"] == "rejected" for row in apps),
            "ghosted": sum(row["outcome"] == "ghosted" for row in apps),
            "withdrawn": sum(row["outcome"] in ("withdrawn", "declined") for row in apps),
            "offers": dict(funnel)["Offer"],
            "accepted": dict(funnel)["Accepted"],
            "per_week": per_week,
        },
        "funnel": funnel,
        "by_channel": group_table(apps, lambda row: row["channel"]),
        "by_source": group_table(apps, lambda row: row["source"].lower()),
        "by_cv": group_table(apps, lambda row: row["cv_version"]),
        "by_score": group_table(apps, score_band),
        "cold": {"applied": len(cold), "talks": reached(cold, SCREENING)},
        "warm": {"applied": len(warm), "talks": reached(warm, SCREENING)},
        "timing": build_timing(apps),
        "silence": build_silence(open_apps, today),
        "weekly": build_weekly(apps, events, outreach, today),
        "skip_reasons": Counter((row["reason"] or "(no reason)").lower() for row in skipped).most_common(8),
        "reject_reasons": Counter(
            row["reason"].lower() for row in apps if row["outcome"] == "rejected" and row["reason"]
        ).most_common(6),
        "outreach": {
            "sent": len(outreach),
            "answered": sum(bool(message["replied_date"]) for message in outreach),
            "by_kind": Counter(message["kind"] for message in outreach).most_common(),
        },
        "due": {kind: len(items) for kind, items in T.due_items(rows).items()},
        "pipeline": build_pipeline(open_apps),
        "quality": data_gaps(rows, apps),
    }
    report["diagnosis"] = [asdict(finding) for finding in diagnose(report, weekly_target)]
    return report


# ---------- the diagnosis ----------


@dataclass
class Finding:
    """One observation: what stands out, the numbers behind it, what to do about it."""

    level: str  # "warn", "good" or "info"
    title: str
    why: str
    do: str


def check_sample_size(m: Report, _target: int | None) -> Iterable[Finding]:
    applied = m["totals"]["applied"]
    if applied < MIN_SAMPLE:
        yield Finding(
            "info",
            "Too early to judge the rates",
            f"{applied} applications sent. Below {MIN_SAMPLE}, one reply changes every percentage.",
            f"Keep the pace, log every application, and look at the rates again after {MIN_SAMPLE}.",
        )


def check_cold_applications(m: Report, _target: int | None) -> Iterable[Finding]:
    cold = m["cold"]
    if cold["applied"] < MIN_SAMPLE:
        return
    cold_rate = rate(cold["talks"], cold["applied"])
    numbers = f"{cold['talks']} of {cold['applied']} cold applications ({cold_rate:.0f}%) led to a conversation"
    if cold_rate < BENCH_COLD - 1:
        yield Finding(
            "warn",
            "Cold applications almost never turn into conversations",
            f"{numbers}. Across 38M+ applications Ashby saw about {BENCH_COLD}% of cold applicants reach an interview.",
            "Before sending more: recheck targeting (seniority, location, eligibility), then the top third "
            "of the CV against five recent target vacancies (playbooks/01-cv-review.md).",
        )
    elif cold_rate >= BENCH_COLD * 2:
        yield Finding(
            "good",
            "The CV and targeting work on cold applications",
            f"{numbers}, well above the usual {BENCH_COLD}% or so.",
            "Do not rewrite the CV. Spend the effort on volume in the same lane and on interview preparation.",
        )


def check_warm_channels(m: Report, _target: int | None) -> Iterable[Finding]:
    applied, cold, warm = m["totals"]["applied"], m["cold"], m["warm"]
    if applied >= MIN_SAMPLE and warm["applied"] == 0 and m["outreach"]["sent"] == 0:
        yield Finding(
            "warn",
            "Everything goes through cold applications",
            f"0 of {applied} applications came through a referral, a direct message or a recruiter. Referred "
            f"candidates reach an interview about {BENCH_REFERRAL}% of the time, cold applicants about {BENCH_COLD}%.",
            "This week write to five people: former colleagues at target companies and hiring managers of roles "
            "already applied to (playbooks/08-outreach.md).",
        )
        return
    if warm["applied"] < 5 or cold["applied"] < MIN_SAMPLE:
        return
    warm_rate, cold_rate = rate(warm["talks"], warm["applied"]), rate(cold["talks"], cold["applied"])
    if warm_rate >= 2 * max(cold_rate, 1):
        yield Finding(
            "good",
            "Warm channels convert far better than cold ones",
            f"Referral, outreach and inbound: {warm['talks']} of {warm['applied']} ({warm_rate:.0f}%) became "
            f"conversations. Cold: {cold['talks']} of {cold['applied']} ({cold_rate:.0f}%).",
            "Move time from cold applications to outreach and to the profile recruiters find "
            "(playbooks/02-linkedin-review.md).",
        )


def check_channel_gap(m: Report, _target: int | None) -> Iterable[Finding]:
    channels = [group for group in m["by_channel"] if group["name"] != NOT_SET and group["applied"] >= 8]
    if len(channels) < 2:
        return

    def talk_rate(group: dict) -> float:
        return rate(group["talks"], group["applied"])

    best, worst = max(channels, key=talk_rate), min(channels, key=talk_rate)
    if best is worst or best["talks"] < 3 or talk_rate(best) < 2 * max(talk_rate(worst), 1):
        return
    yield Finding(
        "info",
        f"'{best['name']}' beats '{worst['name']}'",
        f"{best['name']}: {best['talks']} of {best['applied']} became conversations. "
        f"{worst['name']}: {worst['talks']} of {worst['applied']}.",
        f"Shift effort toward '{best['name']}'. Keep '{worst['name']}' only for strong-fit vacancies.",
    )


def check_interview_stages(m: Report, _target: int | None) -> Iterable[Finding]:
    funnel = dict(m["funnel"])
    talks, interviews, offers = funnel["Talked to a person"], funnel["Interview"], funnel["Offer"]
    if talks >= 5 and interviews <= talks // 3:
        yield Finding(
            "warn",
            "First calls rarely lead to a real interview",
            f"{talks} first conversations, {interviews} went on to an interview.",
            "Review the first-call script: the 90-second pitch, the salary answer and the questions asked "
            "(playbooks/10-interviews.md). Check whether salary or location is ending them.",
        )
    if interviews >= 5 and offers == 0:
        yield Finding(
            "warn",
            "Interviews are not turning into offers",
            f"{interviews} interviews, 0 offers.",
            "Debrief the last three interviews honestly, find the repeated weak spot and run mock "
            "interviews on it (playbooks/10-interviews.md).",
        )


def check_housekeeping(m: Report, _target: int | None) -> Iterable[Finding]:
    stale = m["silence"]["over 30 days"]
    if stale:
        yield Finding(
            "info",
            "Old silent applications clutter the pipeline",
            f"{stale} application(s) have been silent for more than 30 days.",
            "Close them as ghosted (`tracker.py close <id> ghosted`). A late reply can still reopen them.",
        )
    if m["due"]["follow_up"]:
        yield Finding(
            "info",
            "Follow-ups are waiting",
            f"{m['due']['follow_up']} application(s) passed a week without a reply and without a follow-up.",
            "Send one short follow-up each (`tracker.py due` lists them).",
        )
    if m["due"]["no_next_step"]:
        yield Finding(
            "warn",
            "Live conversations without a next step",
            f"{m['due']['no_next_step']} process(es) are in progress with nothing written as the next step.",
            "Ask each contact what happens next and by when, then record it with `tracker.py next`.",
        )


def check_skips(m: Report, _target: int | None) -> Iterable[Finding]:
    looked, skipped = m["totals"]["looked_at"], m["totals"]["skipped"]
    if looked < 30 or skipped / looked <= 0.7 or not m["skip_reasons"]:
        return
    reason, count = m["skip_reasons"][0]
    yield Finding(
        "info",
        "Most of what is found gets skipped",
        f"{skipped} of {looked} vacancies were skipped; the top reason is '{reason}' ({count}).",
        "Tighten the search queries and filters so this kind stops showing up, or reconsider whether "
        "the filter is too strict.",
    )


def check_pace(m: Report, target: int | None) -> Iterable[Finding]:
    if not target or len(m["weekly"]) < 2 or m["totals"]["applied"] < 5:
        return
    last_full_week = m["weekly"][-2]
    if last_full_week["applied"] < target * 0.6:
        yield Finding(
            "info",
            "Last week was below the planned pace",
            f"{last_full_week['applied']} applications in the week of {last_full_week['week']}, the plan is {target}.",
            "Either protect a fixed daily slot for the search or lower the target to something sustainable.",
        )


def check_offers(m: Report, _target: int | None) -> Iterable[Finding]:
    offers = m["totals"]["offers"]
    if offers and not m["totals"]["accepted"]:
        yield Finding(
            "good",
            "There is an offer on the table",
            f"{offers} offer(s) received.",
            "Use it: tell the other companies in process, compare and negotiate (playbooks/11-offer.md).",
        )


CHECKS: list[Callable[[Report, int | None], Iterable[Finding]]] = [
    check_sample_size,
    check_cold_applications,
    check_warm_channels,
    check_channel_gap,
    check_interview_stages,
    check_housekeeping,
    check_skips,
    check_pace,
    check_offers,
]


def diagnose(m: Report, weekly_target: int | None) -> list[Finding]:
    """Plain rules, each showing the numbers it used. The agent explains; the person decides."""
    if m["totals"]["applied"] == 0:
        return [
            Finding(
                "info",
                "No applications yet",
                "The tracker is empty.",
                "Start the daily search (playbooks/06-search.md).",
            )
        ]
    return [finding for check in CHECKS for finding in check(m, weekly_target)]


# ---------- Markdown ----------


def md_table(headers: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return "\n".join(lines)


def group_rows(groups: list[dict]) -> list[list]:
    return [
        [
            group["name"],
            group["applied"],
            f"{group['replied']} ({percent(group['replied'], group['applied'])})",
            f"{group['talks']} ({percent(group['talks'], group['applied'])})",
            group["interviews"],
            group["offers"],
        ]
        for group in groups
    ]


def has_real_groups(groups: list[dict]) -> bool:
    return len(groups) > 1 or (bool(groups) and groups[0]["name"] != NOT_SET)


GROUPINGS = (
    ("By channel (how the application went in)", "by_channel"),
    ("By source (where it was found)", "by_source"),
    ("By CV version", "by_cv"),
    ("By fit score", "by_score"),
)
LEVEL_LABELS = {"warn": "Needs a change", "good": "Working", "info": "Note"}


def brief(m: Report) -> str:
    totals, due, funnel = m["totals"], m["due"], dict(m["funnel"])
    applied = totals["applied"]
    lines = [
        f"Applied {applied} in {m['days_searching']} days ({totals['per_week']}/week). "
        f"In process: {totals['in_process']}. Offers: {totals['offers']}.",
        f"Replies: {funnel['Got any reply']} ({percent(funnel['Got any reply'], applied)}), "
        f"conversations: {funnel['Talked to a person']} ({percent(funnel['Talked to a person'], applied)}), "
        f"rejections: {totals['rejected']}, still silent: {sum(m['silence'].values())}.",
        f"Due today: {due['overdue']} planned step(s), {due['follow_up']} follow-up(s), "
        f"{due['to_apply']} shortlisted to apply, {due['ghost']} to close as ghosted.",
    ]
    lines += [f"{finding['title']}: {finding['do']}" for finding in m["diagnosis"][:2]]
    return "\n".join(lines)


def markdown(m: Report) -> str:
    totals = m["totals"]
    applied = totals["applied"]
    out = [f"# Job search report, {m['date']}", ""]
    if not applied:
        return "\n".join([*out, "No applications in the tracker yet."])

    summary = [
        ["Applications sent", applied],
        ["Per week on average", totals["per_week"]],
        ["In process now (past the application)", totals["in_process"]],
        ["Rejections", totals["rejected"]],
        ["Closed as ghosted", totals["ghosted"]],
        ["Withdrawn or declined by you", totals["withdrawn"]],
        ["Offers", totals["offers"]],
        ["Looked at and skipped", totals["skipped"]],
    ]
    funnel_rows = [[name, count, percent(count, applied) if name != "Looked at" else ""] for name, count in m["funnel"]]
    out += [
        f"Searching for {m['days_searching']} days (first application {m['since']}).",
        "",
        "## Where it stands",
        "",
        md_table(["", ""], summary),
        "",
        "## Funnel",
        "",
        md_table(["Step", "Count", "Of applied"], funnel_rows),
        "",
        "A conversation means a recruiter screen or anything after it.",
        "",
    ]
    for title, key in GROUPINGS:
        if has_real_groups(m[key]):
            out += [f"## {title}", "", md_table(GROUP_COLUMNS, group_rows(m[key])), ""]

    timing = m["timing"]
    out += ["## Timing", ""]
    if timing["median_days_to_reply"] is not None:
        out.append(
            f"- Median time to the first reply: {timing['median_days_to_reply']:g} days "
            f"({timing['replies_with_dates']} replies with dates)."
        )
    if timing["median_days_to_rejection"] is not None:
        days = timing["median_days_to_rejection"]
        out.append(f"- Median time to a rejection without an interview: {days:g} days.")
    silence = ", ".join(f"{label}: {count}" for label, count in m["silence"].items())
    out += [f"- Applications still silent, by age: {silence}.", ""]

    week_rows = [[w["week"], w["applied"], w["talks"], w["follow_ups"], w["outreach"]] for w in m["weekly"]]
    week_columns = ["Week of", "Applied", "Conversations and interviews", "Follow-ups", "Outreach"]
    out += [f"## Last {WEEKS_SHOWN} weeks", "", md_table(week_columns, week_rows), ""]

    if m["pipeline"]:
        rows = [[p["id"], p["company"], p["role"], p["stage"], p["next"] or "not set"] for p in m["pipeline"]]
        out += ["## In process", "", md_table(["Id", "Company", "Role", "Stage", "Next step"], rows), ""]

    outreach = m["outreach"]
    if outreach["sent"]:
        kinds = ", ".join(f"{kind}: {count}" for kind, count in outreach["by_kind"])
        answered = f"{outreach['answered']} answered ({percent(outreach['answered'], outreach['sent'])})"
        out += ["## Outreach", "", f"{outreach['sent']} messages sent, {answered}. {kinds}.", ""]

    if m["skip_reasons"]:
        out += ["## Why vacancies were skipped", "", md_table(["Reason", "Count"], m["skip_reasons"]), ""]
    if m["reject_reasons"]:
        out += ["## Stated rejection reasons", "", md_table(["Reason", "Count"], m["reject_reasons"]), ""]

    out += ["## Diagnosis", ""]
    if not m["diagnosis"]:
        out.append("Nothing stands out. Keep going and review again next week.")
    for finding in m["diagnosis"]:
        out += [
            f"**{LEVEL_LABELS[finding['level']]}: {finding['title']}**",
            "",
            f"- Why: {finding['why']}",
            f"- What to do: {finding['do']}",
            "",
        ]
    if m["quality"]:
        out += ["## Gaps in the data", "", *[f"- {gap}" for gap in m["quality"]], ""]
    return "\n".join(out)


# ---------- HTML ----------

CSS = """
:root {
  --bg: #f6f5f1; --card: #ffffff; --ink: #1c1b19; --muted: #6b6862; --line: #e3e0d8;
  --accent: #1f5f8b; --good: #2e7d4f; --warn: #b4541a;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #161614; --card: #201f1c; --ink: #ecebe6; --muted: #a09d96; --line: #33312c;
    --accent: #7db7de; --good: #74c495; --warn: #e59a63;
  }
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink);
       font: 16px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
main { max-width: 980px; margin: 0 auto; padding: 32px 16px 64px; }
h1 { font-size: 28px; margin: 0 0 4px; }
h2 { font-size: 18px; margin: 36px 0 12px; }
.sub { color: var(--muted); margin: 0 0 24px; }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 12px; }
.tile, .card { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 14px 16px; }
.tile b { display: block; font-size: 28px; line-height: 1.2; }
.tile span { color: var(--muted); font-size: 14px; }
.scroll { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 15px; }
th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--line); }
th { color: var(--muted); font-weight: 600; font-size: 13px; }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; }
.bar { display: grid; grid-template-columns: 170px 1fr 90px; gap: 10px; align-items: center;
       margin: 6px 0; font-size: 15px; }
.bar .track { background: var(--line); border-radius: 4px; height: 18px; }
.bar .fill { background: var(--accent); height: 18px; border-radius: 4px; min-width: 2px; }
.bar .num { text-align: right; font-variant-numeric: tabular-nums; color: var(--muted); }
.weeks { display: flex; align-items: flex-end; gap: 8px; height: 150px; padding-top: 18px; }
.week { flex: 1; height: 100%; display: flex; flex-direction: column; justify-content: flex-end;
        text-align: center; font-size: 12px; color: var(--muted); }
.week i { display: block; background: var(--accent); border-radius: 4px 4px 0 0; min-height: 2px; }
.week b { color: var(--ink); font-size: 13px; }
.finding { border-left: 4px solid var(--muted); margin: 10px 0; }
.finding.warn { border-left-color: var(--warn); }
.finding.good { border-left-color: var(--good); }
.finding h3 { margin: 0 0 6px; font-size: 16px; }
.finding p { margin: 4px 0; color: var(--muted); }
.finding p b { color: var(--ink); }
.note { color: var(--muted); margin-top: 32px; }
@media (max-width: 560px) { .bar { grid-template-columns: 110px 1fr 70px; } }
"""


def html_section(title: str, body: str, scroll: bool = False) -> str:
    card_class = "card scroll" if scroll else "card"
    return f'<h2>{html.escape(title)}</h2><div class="{card_class}">{body}</div>'


def html_bars(rows: list[tuple[str, int, str]]) -> str:
    """Horizontal bars. Each row is (label, value, text shown on the right)."""
    longest = max([value for _, value, _ in rows] + [1])
    bars = []
    for label, value, text in rows:
        width = min(100.0, 100 * value / longest)
        bars.append(
            f'<div class="bar"><span>{html.escape(label)}</span>'
            f'<div class="track"><div class="fill" style="width:{width:.1f}%"></div></div>'
            f'<span class="num">{html.escape(text)}</span></div>'
        )
    return "".join(bars)


def html_table(headers: list[str], rows: list[list], numeric_from: int = 1) -> str:
    """A table whose columns from `numeric_from` onwards are right-aligned."""

    def cells(tag: str, values: list) -> str:
        cells_html = []
        for index, value in enumerate(values):
            css = ' class="num"' if index >= numeric_from else ""
            cells_html.append(f"<{tag}{css}>{html.escape(str(value))}</{tag}>")
        return "".join(cells_html)

    body = "".join(f"<tr>{cells('td', row)}</tr>" for row in rows)
    return f"<table><tr>{cells('th', headers)}</tr>{body}</table>"


def html_weeks(weekly: list[dict]) -> str:
    peak = max([week["applied"] for week in weekly] + [1])
    columns = "".join(
        f'<div class="week"><b>{week["applied"]}</b>'
        f'<i style="height:{100 * week["applied"] / peak:.0f}%"></i>{html.escape(week["week"][5:])}</div>'
        for week in weekly
    )
    return f'<div class="weeks">{columns}</div>'


def html_findings(findings: list[dict]) -> str:
    if not findings:
        return '<div class="card">Nothing stands out. Review again next week.</div>'
    return "".join(
        f'<div class="card finding {html.escape(finding["level"])}"><h3>{html.escape(finding["title"])}</h3>'
        f"<p><b>Why:</b> {html.escape(finding['why'])}</p>"
        f"<p><b>What to do:</b> {html.escape(finding['do'])}</p></div>"
        for finding in findings
    )


def render_html(m: Report) -> str:
    """A self-contained page: no scripts, no external files, light and dark."""
    totals, funnel = m["totals"], dict(m["funnel"])
    applied = totals["applied"]
    tiles = [
        ("Applications", applied),
        ("Per week", totals["per_week"]),
        ("Conversations", funnel["Talked to a person"]),
        ("In process", totals["in_process"]),
        ("Rejections", totals["rejected"]),
        ("Offers", totals["offers"]),
    ]
    tile_html = "".join(
        f'<div class="tile"><b>{html.escape(str(value))}</b><span>{html.escape(label)}</span></div>'
        for label, value in tiles
    )
    funnel_bars = [(name, count, f"{count} · {percent(count, applied)}") for name, count in m["funnel"][1:]]
    silence_bars = [(label, count, str(count)) for label, count in m["silence"].items()]

    parts = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>Job search report</title><style>{CSS}</style></head><body><main>",
        "<h1>Job search report</h1>",
        f'<p class="sub">{html.escape(m["date"])} · day {m["days_searching"]} of the search</p>',
        f'<div class="tiles">{tile_html}</div>',
        html_section("Funnel", html_bars(funnel_bars)),
    ]
    for title, key in GROUPINGS:
        if has_real_groups(m[key]):
            parts.append(html_section(title, html_table(GROUP_COLUMNS, group_rows(m[key])), scroll=True))
    parts += [
        html_section("Applications per week", html_weeks(m["weekly"])),
        html_section("Still silent", html_bars(silence_bars)),
    ]
    if m["pipeline"]:
        rows = [[p["company"], p["role"], p["stage"], p["next"] or "not set"] for p in m["pipeline"]]
        table = html_table(["Company", "Role", "Stage", "Next step"], rows, numeric_from=99)
        parts.append(html_section("In process", table, scroll=True))
    parts += ["<h2>Diagnosis</h2>", html_findings(m["diagnosis"])]
    if m["quality"]:
        gaps = "".join(f"<p>{html.escape(gap)}</p>" for gap in m["quality"])
        parts.append(html_section("Gaps in the data", gaps))
    parts.append(
        '<p class="note">Benchmarks: Ashby Talent Trends (2021–2024, mostly US tech). '
        "A scale, never a promise. See reference/benchmarks.md.</p></main></body></html>"
    )
    return "".join(parts)


# ---------- command line ----------


def write_file(path_text: str, content: str, label: str) -> None:
    path = Path(path_text)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"{label} written to {path}")


def main() -> None:
    T.use_utf8_output()
    parser = argparse.ArgumentParser(description="Job search metrics and diagnosis.")
    parser.add_argument("--data", help="tracker folder (default: my/tracker, or $JOBSEARCH_DATA)")
    parser.add_argument("--since", type=T.valid_date, help="only count from this date (YYYY-MM-DD)")
    parser.add_argument("--weekly-target", type=int, help="planned applications per week")
    parser.add_argument("--brief", action="store_true", help="a few lines for the start of a session")
    parser.add_argument("--json", action="store_true", help="print every number as JSON")
    parser.add_argument("--html", metavar="FILE", help="write a self-contained dashboard page")
    parser.add_argument("--out", metavar="FILE", help="write the Markdown report to a file")
    args = parser.parse_args()

    data = T.data_dir(args)
    if not (data / "applications.csv").exists():
        sys.exit(f"No tracker in {data}. Run: python3 tools/tracker.py init")
    report = compute(data, args.since, args.weekly_target)

    if args.html:
        write_file(args.html, render_html(report), "Dashboard")
    if args.out:
        write_file(args.out, markdown(report), "Report")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, default=str))
    elif args.brief:
        print(brief(report))
    elif not (args.html or args.out):
        print(markdown(report))


if __name__ == "__main__":
    main()
