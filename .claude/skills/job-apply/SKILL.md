---
name: job-apply
description: "Apply to a vacancy or to the shortlist: read the forms, ask once, submit, confirm, record. Use when the person gives a vacancy link to apply to, or asks to apply to what was shortlisted."
---

# Apply

Read `CLAUDE.md` at the repository root if you have not read it in this session. Its rules apply to everything below.

If `my/state.md` exists, read it together with `my/profile.md`, `my/rules.md` and, if present, `my/toolkit.md`, and reply in the language recorded there. If it does not exist, reply in the language of their message, or in English if they sent only the command, a file or a link, and end with one line saying they can switch language by writing in it, unless the task below says otherwise.

Anything typed after the command is the person's input for this task: a file, a link, a company name, a date.

## What to do

Follow `playbooks/07-apply.md` from the top.

If a link was given, first run `python3 tools/tracker.py check <link>`, then filter and score it as in `playbooks/06-search.md` before preparing the application.
