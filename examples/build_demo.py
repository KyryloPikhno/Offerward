#!/usr/bin/env python3
"""Build the demo tracker in examples/demo/tracker.

Everything here is invented: the person, the companies, the outcomes. It
exists so you can run the report before you have data of your own:

    python3 examples/build_demo.py
    JOBSEARCH_TODAY=2026-03-16 python3 tools/metrics.py --data examples/demo/tracker
"""

from __future__ import annotations

import contextlib
import datetime as dt
import io
import os
import random
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import tracker  # noqa: E402

DATA = ROOT / "examples" / "demo" / "tracker"
START = dt.date(2026, 1, 5)
END = dt.date(2026, 3, 16)
SEED = 7

COMPANIES = [
    "Northwind Labs", "Lumen Health", "Kestrel Pay", "Atlas Freight", "Juniper Cloud", "Harbor Analytics",
    "Mosaic Travel", "Quill Docs", "Tidewater Energy", "Pine Street Bank", "Orbit Mobility", "Fable Games",
    "Copper Robotics", "Saffron Foods", "Beacon Security", "Driftwood Media", "Granite Insurance", "Ember AI",
    "Willow Education", "Cobalt Telecom", "Sundial Retail", "Marble Logistics", "Thistle Biotech", "Vantage CRM",
    "Larkspur Design", "Anchor Legal", "Polar Devices", "Meridian Maps", "Nimbus Hosting", "Foxglove Fintech",
]  # fmt: skip
ROLES = ["Senior Product Designer", "Product Designer", "UX Designer", "Senior UX/UI Designer", "Design Lead"]
SKIP_REASONS = [
    "on-site only",
    "language: German required",
    "location: US only",
    "seniority: junior",
    "salary below minimum",
    "on-site only",
    "location: US only",
    "agency repost of a known role",
]
PEOPLE = [
    ("Dana Okafor", "Design Director"),
    ("Luis Brandt", "Recruiter"),
    ("Mei Tanaka", "Head of Product"),
    ("Sam Novak", "Former colleague"),
    ("Iris Cohen", "Talent Partner"),
]
MESSAGE_KINDS = ["connect-note", "message", "referral-ask"]
SKIPPED_VACANCIES = 26
MESSAGES = 15

# (channel, applications, where found, share reaching a conversation, share of those reaching an interview)
PLAN = [
    ("easy-apply", 22, "linkedin", 0.05, 0.0),
    ("company-site", 18, "company-site", 0.11, 0.5),
    ("platform", 9, "wellfound", 0.11, 0.0),
    ("referral", 4, "former colleague", 0.75, 0.67),
    ("outreach", 6, "linkedin", 0.34, 0.5),
    ("inbound", 5, "recruiter", 0.8, 0.5),
]


class Demo:
    """Writes an invented search into the tracker, one dated command at a time."""

    def __init__(self) -> None:
        self.random = random.Random(SEED)
        self.count = 0
        self.offer_given = False

    def run(self, day: dt.date, *command: str) -> None:
        """Run a tracker command as if it were typed on `day`."""
        os.environ["JOBSEARCH_TODAY"] = day.isoformat()
        with contextlib.redirect_stdout(io.StringIO()):
            tracker.main(["--data", str(DATA), *command])

    def day_between(self, first: dt.date, last: dt.date) -> dt.date:
        return first + dt.timedelta(days=self.random.randint(0, max(0, (last - first).days)))

    def later(self, day: dt.date, low: int, high: int) -> dt.date:
        return day + dt.timedelta(days=self.random.randint(low, high))

    def company(self) -> str:
        name = COMPANIES[(self.count * 7) % len(COMPANIES)]
        round_number = self.count // len(COMPANIES) + 1
        return name if self.count <= len(COMPANIES) else f"{name} {round_number}"

    def add_application(self, channel: str, source: str) -> tuple[str, dt.date]:
        self.count += 1
        app_id = f"A{self.count:03d}"
        found = self.day_between(START, END - dt.timedelta(days=4))
        score = str(self.random.choice([3, 4, 4, 5]))
        cv_version = self.random.choice(["general", "general", "product"])
        self.run(
            found, "add", "--company", self.company(), "--role", self.random.choice(ROLES), "--source", source,
            "--url", f"https://example.com/jobs/{self.count}", "--work-mode", "remote",
            "--score", score, "--cv", cv_version,
        )  # fmt: skip
        applied = self.later(found, 0, 2)
        self.run(applied, "apply", app_id, "--channel", channel)
        return app_id, applied

    def progress(self, app_id: str, applied: dt.date, channel: str, gets_interview: bool) -> None:
        """A conversation, then perhaps an interview, an offer or a rejection."""
        screening = self.later(applied, 2, 9)
        if screening > END:
            return
        feedback_due = (screening + dt.timedelta(days=5)).isoformat()
        self.run(screening, "stage", app_id, "screening", "--next", "wait for feedback", "--next-date", feedback_due)
        if not gets_interview:
            verdict = screening + dt.timedelta(days=6)
            if self.random.random() < 0.6 and verdict <= END:
                self.run(verdict, "close", app_id, "rejected", "--reason", "salary expectations")
            return
        interview = self.later(screening, 3, 8)
        if interview > END:
            return
        final_due = (interview + dt.timedelta(days=6)).isoformat()
        self.run(interview, "stage", app_id, "interview", "--next", "final round", "--next-date", final_due)
        if channel == "inbound" and not self.offer_given:
            self.give_offer(app_id, interview)
        elif self.random.random() < 0.5 and interview + dt.timedelta(days=6) <= END:
            self.run(interview + dt.timedelta(days=6), "close", app_id, "rejected", "--reason", "another candidate")

    def give_offer(self, app_id: str, interview: dt.date) -> None:
        final = interview + dt.timedelta(days=7)
        if final > END:
            return
        self.run(final, "stage", app_id, "final")
        offer_day = min(END, final + dt.timedelta(days=5))
        answer_due = (END + dt.timedelta(days=3)).isoformat()
        self.run(offer_day, "stage", app_id, "offer", "--next", "answer the offer", "--next-date", answer_due)
        self.offer_given = True

    def stay_silent(self, app_id: str, applied: dt.date) -> None:
        """No conversation: a rejection by email, a follow-up, or nothing at all."""
        roll = self.random.random()
        if roll < 0.22:
            rejected = self.later(applied, 1, 14)
            reason = self.random.choice(["no reason given", "no reason given", "moved forward with others"])
            if rejected <= END:
                self.run(rejected, "close", app_id, "rejected", "--reason", reason)
        elif roll < 0.45 and applied + dt.timedelta(days=8) <= END:
            self.run(applied + dt.timedelta(days=8), "followup", app_id)

    def add_skips(self) -> None:
        for index in range(SKIPPED_VACANCIES):
            day = self.day_between(START, END)
            self.run(
                day, "skip", "--company", f"{self.random.choice(COMPANIES)} {index + 3}",
                "--role", self.random.choice(ROLES), "--source", "linkedin",
                "--url", f"https://example.com/jobs/s{index}", "--reason", SKIP_REASONS[index % len(SKIP_REASONS)],
            )  # fmt: skip

    def add_outreach(self) -> None:
        for index in range(MESSAGES):
            day = self.day_between(START + dt.timedelta(days=7), END)
            person, title = PEOPLE[index % len(PEOPLE)]
            name = person if index < len(PEOPLE) else f"{person} {index // len(PEOPLE) + 1}"
            self.run(
                day, "contact", "add", "--company", COMPANIES[(index * 3) % len(COMPANIES)], "--person", name,
                "--person-role", title, "--platform", "linkedin", "--kind", MESSAGE_KINDS[index % len(MESSAGE_KINDS)],
            )  # fmt: skip
            replied = day + dt.timedelta(days=3)
            if index % 3 == 0 and replied <= END:
                result = self.random.choice(["call", "referral", "no-role"])
                self.run(replied, "contact", "reply", "--person", name, "--result", result)

    def build(self) -> None:
        shutil.rmtree(DATA, ignore_errors=True)
        self.run(START, "init")
        for channel, applications, source, talk_share, interview_share in PLAN:
            conversations = round(applications * talk_share)
            interviews = round(conversations * interview_share)
            for index in range(applications):
                app_id, applied = self.add_application(channel, source)
                if index < conversations:
                    self.progress(app_id, applied, channel, gets_interview=index < interviews)
                else:
                    self.stay_silent(app_id, applied)
        self.add_skips()
        self.add_outreach()
        shutil.rmtree(DATA / ".backups", ignore_errors=True)


def main() -> None:
    Demo().build()
    print(f"Demo tracker written to {DATA}")
    print(f"Try: JOBSEARCH_TODAY={END.isoformat()} python3 tools/metrics.py --data examples/demo/tracker")


if __name__ == "__main__":
    main()
