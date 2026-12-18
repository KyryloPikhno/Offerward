---
name: job-email-setup
description: "Connect Gmail, write the email outreach policy, approve templates and attachments. Use when the person wants email outreach set up, Gmail connected, or the email policy changed."
---

# Email setup

Read `CLAUDE.md` at the repository root if you have not read it in this session. Its rules apply to everything below.

If `my/state.md` exists, read it together with `my/profile.md`, `my/rules.md` and, if present, `my/toolkit.md`, and reply in the language recorded there. If it does not exist, reply in the language of their message, or in English if they sent only the command, a file or a link, and end with one line saying they can switch language by writing in it, unless the task below says otherwise.

Anything typed after the command is the person's input for this task: a file, a link, a company name, a date.

## What to do

Read `docs/email.md` and `playbooks/16-email-outreach.md` first.

1. Check what exists: `python3 tools/mailer.py status`, and whether a Gmail connector or tool is available in this session.
2. Explain in their language the two ways in (the Gmail connector for reading; `tools/mailer.py` for policy-checked sending with attachments), what each can and cannot do, and that autonomous sending stays off until they enable the policy themselves.
3. Run `python3 tools/mailer.py init`, then fill `my/email/policy.json` with them: sender, limits, allowed categories. Defaults stay conservative. Targeting (roles, locations, salary floor) stays in `my/profile.md` and `my/strategy.md`, the one source of truth.
4. If they want sending from here, walk them through `docs/email.md` 'Connecting Gmail': they create the Google OAuth client and run `python3 tools/mailer.py auth` themselves (rule 6: their hands sign in, you never see the password or the code).
5. If they want any template sent without asking, adapt it from `templates/messages.md`, get their yes on the exact wording, record it in the policy under `approved_templates` and in `my/rules.md`.
6. A CV to attach is approved with `python3 tools/mailer.py policy attach` only after their yes on that exact file.
7. Finish with `python3 tools/mailer.py policy check` and a short summary of what is on, what is off, and what sending will still ask them.
