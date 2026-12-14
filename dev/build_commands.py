#!/usr/bin/env python3
"""Generate the Claude Code skills from the one list below.

A command is a named entry point: `/job-cv` reviews a CV, `/job-find` looks
for vacancies. Each command is written out as a Claude Code skill:

    .claude/skills/<name>/SKILL.md     /<name>

To add or change a command, edit COMMANDS and run:

    python3 dev/build_commands.py

Never edit the generated files by hand; the tests fail when they drift.
"""

from __future__ import annotations

import json
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_FOLDERS = (ROOT / ".claude" / "skills",)
PREFIX = "job-"

PREAMBLE = """\
Read `CLAUDE.md` at the repository root if you have not read it in this session. Its rules apply to everything below.

If `my/state.md` exists, read it together with `my/profile.md`, `my/rules.md` and, if present, \
`my/toolkit.md`, and reply in the language recorded there. If it does not exist, reply in the language of \
their message, or in English if they sent only the command, a file or a link, and end with one line saying \
they can switch language by writing in it, unless the task below says otherwise.

Anything typed after the command is the person's input for this task: a file, a link, a company name, a date."""


@dataclass(frozen=True)
class Command:
    """One entry point. `name` is what the person types; `task` is what the agent does."""

    name: str
    title: str
    summary: str  # one line for help and tables
    when: str  # when an agent should pick this command on its own
    task: str  # the instructions, after the shared preamble

    @property
    def description(self) -> str:
        return f"{self.summary} {self.when}"

    @property
    def body(self) -> str:
        return f"# {self.title}\n\n{PREAMBLE}\n\n## What to do\n\n{self.task}\n"


def playbook(path: str, extra: str = "") -> str:
    task = f"Follow `{path}` from the top."
    return f"{task}\n\n{extra}" if extra else task


COMMANDS = [
    Command(
        name="job-start",
        title="Start or continue the search",
        summary="Start the full job search, or continue it from where the last session stopped.",
        when="Use when the person says start, continue, or asks for help finding a job.",
        task=(
            "If `my/state.md` does not exist, this is a first run. If the person only typed start, follow "
            "`playbooks/00-start.md` from the top: the first message says what you can do and asks for the "
            "language and what they need. If they asked for the job search itself, ask only for the language "
            "and continue from section 3 of that playbook.\n\n"
            "If it exists, give the short status described in `CLAUDE.md` under "
            '"Start of every session" and continue with the current stage.'
        ),
    ),
    Command(
        name="job-cv",
        title="CV review",
        summary="Review a CV or resume: a score, what works, what to change with the text ready, a clean PDF.",
        when="Use when the person asks to check, improve, tailor or create a CV or resume.",
        task=playbook(
            "playbooks/01-cv-review.md",
            "This works without the full search. Do not open with questions: work out the target from the "
            "documents, as the playbook says.",
        ),
    ),
    Command(
        name="job-linkedin",
        title="LinkedIn review",
        summary="Review a LinkedIn profile, photo and settings: a score, what works, what to change, ready text.",
        when="Use when the person asks to check or improve their LinkedIn profile or to be found by recruiters.",
        task=playbook(
            "playbooks/02-linkedin-review.md",
            "This works without the full search. Do not open with questions: work out the target from the "
            "documents, as the playbook says.",
        ),
    ),
    Command(
        name="job-chances",
        title="Chances",
        summary="Assess the chances honestly, for one vacancy or for the whole search, with the evidence shown.",
        when="Use when the person asks about their chances, whether a vacancy is worth it, or why nobody replies.",
        task=playbook(
            "playbooks/13-chances.md",
            "If a vacancy link or text was given, do version 1. Otherwise do version 2.",
        ),
    ),
    Command(
        name="job-strategy",
        title="Search strategy",
        summary="Set the positioning, check it against the market, pick target companies and a weekly plan.",
        when="Use when the person asks what to aim for, what pay is realistic, or which companies to target.",
        task=playbook("playbooks/04-strategy.md"),
    ),
    Command(
        name="job-platforms",
        title="Where to look",
        summary="Choose the job platforms for this role and country, and list what to register for.",
        when="Use when the person asks where to search, which job boards to use, or what to sign up for.",
        task=playbook("playbooks/05-platforms.md"),
    ),
    Command(
        name="job-find",
        title="Find vacancies",
        summary="Run the daily search: collect new vacancies, filter, score and record every decision.",
        when="Use when the person asks to find or look for vacancies, or to run today's search.",
        task=playbook("playbooks/06-search.md"),
    ),
    Command(
        name="job-apply",
        title="Apply",
        summary="Apply to a vacancy or to the shortlist: read the forms, ask once, submit, confirm, record.",
        when="Use when the person gives a vacancy link to apply to, or asks to apply to what was shortlisted.",
        task=playbook(
            "playbooks/07-apply.md",
            "If a link was given, first run `python3 tools/tracker.py check <link>`, then filter and score it "
            "as in `playbooks/06-search.md` before preparing the application.",
        ),
    ),
    Command(
        name="job-outreach",
        title="Write to people",
        summary="Find the right person and draft a referral request, a note to a recruiter or a follow-up.",
        when="Use when the person asks for a referral, a message to a recruiter or manager, or a follow-up.",
        task=playbook("playbooks/08-outreach.md"),
    ),
    Command(
        name="job-email-setup",
        title="Email setup",
        summary="Connect Gmail, write the email outreach policy, approve templates and attachments.",
        when="Use when the person wants email outreach set up, Gmail connected, or the email policy changed.",
        task=(
            "Read `docs/email.md` and `playbooks/16-email-outreach.md` first.\n\n"
            "1. Check what exists: `python3 tools/mailer.py status`, and whether a Gmail connector or tool is "
            "available in this session.\n"
            "2. Explain in their language the two ways in (the Gmail connector for reading; `tools/mailer.py` "
            "for policy-checked sending with attachments), what each can and cannot do, and that autonomous "
            "sending stays off until they enable the policy themselves.\n"
            "3. Run `python3 tools/mailer.py init`, then fill `my/email/policy.json` with them: sender, limits, "
            "allowed categories. Defaults stay conservative. Targeting (roles, locations, salary floor) stays "
            "in `my/profile.md` and `my/strategy.md`, the one source of truth.\n"
            "4. If they want sending from here, walk them through `docs/email.md` 'Connecting Gmail': they "
            "create the Google OAuth client and run `python3 tools/mailer.py auth` themselves (rule 6: their "
            "hands sign in, you never see the password or the code).\n"
            "5. If they want any template sent without asking, adapt it from `templates/messages.md`, get their "
            "yes on the exact wording, record it in the policy under `approved_templates` and in `my/rules.md`.\n"
            "6. A CV to attach is approved with `python3 tools/mailer.py policy attach` only after their yes on "
            "that exact file.\n"
            "7. Finish with `python3 tools/mailer.py policy check` and a short summary of what is on, what is "
            "off, and what sending will still ask them."
        ),
    ),
    Command(
        name="job-email-outreach",
        title="Email outreach",
        summary="Find companies and published addresses, write personalised emails, send under the policy, "
        "follow up.",
        when="Use when the person asks to email companies or recruiters, apply by email, or run the email "
        "outreach loop.",
        task=playbook(
            "playbooks/16-email-outreach.md",
            "If `my/email/policy.json` does not exist or `python3 tools/mailer.py status` shows no workspace, "
            "offer `job-email-setup` first. Never guess an address, and never send without the approval the "
            "playbook requires.",
        ),
    ),
    Command(
        name="job-inbox",
        title="Process replies",
        summary="Go through replies and recruiter messages, update the tracker and draft the answers.",
        when="Use when a reply arrived, a recruiter wrote first, or the person asks to check the inbox.",
        task=playbook("playbooks/09-inbox.md"),
    ),
    Command(
        name="job-interview",
        title="Interview",
        summary="Prepare for an interview, run a mock interview, or debrief after one.",
        when="Use when an interview or test task is coming up, or one has just finished.",
        task=playbook(
            "playbooks/10-interviews.md",
            "This works without the full search. Ask for the company, the role, the stage and the date "
            "if they were not given.",
        ),
    ),
    Command(
        name="job-offer",
        title="Offer",
        summary="Check an offer, compare the options, prepare the negotiation and close the search.",
        when="Use when the person received an offer, wants to negotiate, or has accepted and needs to wrap up.",
        task=playbook(
            "playbooks/11-offer.md",
            "This works without the full search. Ask for the written offer and for what matters most to "
            "them if there is no profile yet.",
        ),
    ),
    Command(
        name="job-review",
        title="Weekly review",
        summary="Show the numbers by channel, diagnose what is and is not working, agree on changes.",
        when="Use when the person asks how the search is going, wants metrics, or says nothing is working.",
        task=playbook("playbooks/12-review.md"),
    ),
    Command(
        name="job-daily",
        title="The daily run",
        summary="Do a whole day of the search in one go: replies, follow-ups, new vacancies, applications, report.",
        when="Use for the scheduled daily run, or when the person asks to do today's work or to run on autopilot.",
        task=playbook(
            "playbooks/14-daily.md",
            "If nobody is in the conversation, treat the run as unattended: ask nothing, do what the autonomy "
            'level allows, queue the rest under "Needs you", and always finish with the report.',
        ),
    ),
    Command(
        name="job-schedule",
        title="Set up the automatic daily run",
        summary="Agree on the limits and approvals for unattended runs and set up the daily schedule.",
        when="Use when the person wants the search to run by itself every day.",
        task=(
            "Read `playbooks/14-daily.md` and `docs/automation.md`.\n\n"
            "1. Explain in the person's language what an unattended run does at each autonomy level and what "
            "always stays with them.\n"
            '2. Agree on the settings listed under "Setting up the schedule" in the playbook and write them '
            'into `my/profile.md` under "Automation".\n'
            "3. If they want messages sent without asking, show each template from `templates/messages.md` "
            "adapted to them, and record the ones they approve in `my/rules.md` with the exact situation.\n"
            "4. Show the scheduling steps for their agent from `docs/automation.md`. They set up the schedule "
            "themselves, or approve the exact command before you do it.\n"
            "5. Offer one attended daily run now, so they see what will happen."
        ),
    ),
    Command(
        name="job-skills",
        title="Add-ons",
        summary="Choose add-on skills and tools from other projects for this search, install them with approval, "
        "fit them in.",
        when="Use when the person asks which skills, plugins or tools to add, or wants other job search "
        "projects to work together with this one.",
        task=playbook("playbooks/15-skills.md"),
    ),
    Command(
        name="job-status",
        title="Status",
        summary="Show in a few lines where the search stands and what is due today.",
        when="Use when the person asks for a quick status or what to do today.",
        task=(
            "Run `python3 tools/metrics.py --brief` and `python3 tools/tracker.py due`.\n\n"
            "Report in the person's language, in ten lines at most: the current stage, the numbers, what is due "
            "today, what waits on them, and the one step you suggest next. Change nothing."
        ),
    ),
    Command(
        name="job-help",
        title="Help",
        summary="List the commands and what each one does.",
        when="Use when the person asks what you can do or which commands exist.",
        task=(
            'List every command from the table in `CLAUDE.md` under "Commands", one line each, translated into '
            "the person's language. Add that they can also describe what they need in their own words, and that "
            "`job-start` runs the whole search step by step."
        ),
    ),
]


def skill_file(command: Command) -> str:
    """A SKILL.md in the Agent Skills format: YAML front matter, then Markdown."""
    return f"---\nname: {command.name}\ndescription: {json.dumps(command.description)}\n---\n\n{command.body}"


def expected_files() -> dict[Path, str]:
    """Every generated file and its exact content."""
    files: dict[Path, str] = {}
    for command in COMMANDS:
        for folder in SKILL_FOLDERS:
            files[folder / command.name / "SKILL.md"] = skill_file(command)
    return files


def stale_files(expected: dict[Path, str]) -> list[Path]:
    """Generated files left over from a command that no longer exists."""
    leftovers = []
    for folder in SKILL_FOLDERS:
        if folder.exists():
            leftovers += [
                path for path in folder.iterdir() if path.name.startswith(PREFIX) and path / "SKILL.md" not in expected
            ]
    return leftovers


def markdown_table() -> str:
    """The command table, for pasting into CLAUDE.md and README.md."""
    rows = ["| Command | What it does |", "|---|---|"]
    rows += [f"| `{command.name}` | {command.summary} |" for command in COMMANDS]
    return "\n".join(rows)


def main() -> None:
    expected = expected_files()
    for leftover in stale_files(expected):
        if leftover.is_dir():
            shutil.rmtree(leftover)
        else:
            leftover.unlink()
        print(f"removed {leftover.relative_to(ROOT)}")
    written = 0
    for path, content in expected.items():
        if path.exists() and path.read_text(encoding="utf-8") == content:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        written += 1
    print(f"{len(COMMANDS)} commands, {len(expected)} files, {written} written")
    if "--table" in sys.argv:
        print(markdown_table())


if __name__ == "__main__":
    main()
