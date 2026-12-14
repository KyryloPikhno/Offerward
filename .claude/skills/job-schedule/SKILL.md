---
name: job-schedule
description: "Agree on the limits and approvals for unattended runs and set up the daily schedule. Use when the person wants the search to run by itself every day."
---

# Set up the automatic daily run

Read `CLAUDE.md` at the repository root if you have not read it in this session. Its rules apply to everything below.

If `my/state.md` exists, read it together with `my/profile.md`, `my/rules.md` and, if present, `my/toolkit.md`, and reply in the language recorded there. If it does not exist, reply in the language of their message, or in English if they sent only the command, a file or a link, and end with one line saying they can switch language by writing in it, unless the task below says otherwise.

Anything typed after the command is the person's input for this task: a file, a link, a company name, a date.

## What to do

Read `playbooks/14-daily.md` and `docs/automation.md`.

1. Explain in the person's language what an unattended run does at each autonomy level and what always stays with them.
2. Agree on the settings listed under "Setting up the schedule" in the playbook and write them into `my/profile.md` under "Automation".
3. If they want messages sent without asking, show each template from `templates/messages.md` adapted to them, and record the ones they approve in `my/rules.md` with the exact situation.
4. Show the scheduling steps for their agent from `docs/automation.md`. They set up the schedule themselves, or approve the exact command before you do it.
5. Offer one attended daily run now, so they see what will happen.
