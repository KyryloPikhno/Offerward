---
name: job-start
description: "Start the full job search, or continue it from where the last session stopped. Use when the person says start, continue, or asks for help finding a job."
---

# Start or continue the search

Read `CLAUDE.md` at the repository root if you have not read it in this session. Its rules apply to everything below.

If `my/state.md` exists, read it together with `my/profile.md`, `my/rules.md` and, if present, `my/toolkit.md`, and reply in the language recorded there. If it does not exist, reply in the language of their message, or in English if they sent only the command, a file or a link, and end with one line saying they can switch language by writing in it, unless the task below says otherwise.

Anything typed after the command is the person's input for this task: a file, a link, a company name, a date.

## What to do

If `my/state.md` does not exist, this is a first run. If the person only typed start, follow `playbooks/00-start.md` from the top: the first message says what you can do and asks for the language and what they need. If they asked for the job search itself, ask only for the language and continue from section 3 of that playbook.

If it exists, give the short status described in `CLAUDE.md` under "Start of every session" and continue with the current stage.
