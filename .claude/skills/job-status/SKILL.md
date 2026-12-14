---
name: job-status
description: "Show in a few lines where the search stands and what is due today. Use when the person asks for a quick status or what to do today."
---

# Status

Read `CLAUDE.md` at the repository root if you have not read it in this session. Its rules apply to everything below.

If `my/state.md` exists, read it together with `my/profile.md`, `my/rules.md` and, if present, `my/toolkit.md`, and reply in the language recorded there. If it does not exist, reply in the language of their message, or in English if they sent only the command, a file or a link, and end with one line saying they can switch language by writing in it, unless the task below says otherwise.

Anything typed after the command is the person's input for this task: a file, a link, a company name, a date.

## What to do

Run `python3 tools/metrics.py --brief` and `python3 tools/tracker.py due`.

Report in the person's language, in ten lines at most: the current stage, the numbers, what is due today, what waits on them, and the one step you suggest next. Change nothing.
