---
name: job-email-outreach
description: "Find companies and published addresses, write personalised emails, send under the policy, follow up. Use when the person asks to email companies or recruiters, apply by email, or run the email outreach loop."
---

# Email outreach

Read `CLAUDE.md` at the repository root if you have not read it in this session. Its rules apply to everything below.

If `my/state.md` exists, read it together with `my/profile.md`, `my/rules.md` and, if present, `my/toolkit.md`, and reply in the language recorded there. If it does not exist, reply in the language of their message, or in English if they sent only the command, a file or a link, and end with one line saying they can switch language by writing in it, unless the task below says otherwise.

Anything typed after the command is the person's input for this task: a file, a link, a company name, a date.

## What to do

Follow `playbooks/16-email-outreach.md` from the top.

If `my/email/policy.json` does not exist or `python3 tools/mailer.py status` shows no workspace, offer `job-email-setup` first. Never guess an address, and never send without the approval the playbook requires.
