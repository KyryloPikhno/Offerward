# Running it every day by itself

The agent can do a whole day of the search with nobody watching: read replies, send follow-ups, find and score new vacancies, apply, write to recruiters, and leave you a short list of what needs you. This page explains what that involves and how to switch it on.

Set it up with the agent first:

```text
job-schedule
```

It asks for your limits and approvals, writes them into `my/profile.md`, and offers one run with you watching.

## What runs by itself, and what never does

| | Level 0, prepare | Level 1, confirm | Level 2, delegate |
|---|---|---|---|
| Reads replies and updates the tracker | yes | yes | yes |
| Finds, filters, scores vacancies | yes | yes | yes |
| Prepares applications and drafts messages | yes | yes | yes |
| Submits applications whose answers you already approved | no | no | yes |
| Sends messages from templates you approved | no | no | yes |
| Sends any other message, answers a recruiter | waits for you | waits for you | waits for you |
| Passwords, codes, CAPTCHAs, tests, accepting terms | always you | always you | always you |

At level 1 an unattended run still saves most of the work: you open the report, read the prepared applications and say yes once.

Start at level 1 for a week. Move to level 2 when the prepared applications are ones you would have sent unchanged.

## What it needs

- **Your computer on and awake** at the scheduled time, with the repository on it.
- **A browser tool that works in unattended runs**, signed in to the platforms, if you want it to read job boards and submit forms. Without one, the run covers mail, the tracker, public vacancy feeds and preparation.
- **Mail access**, if you want replies processed.
- **Permission settings** that let the agent edit files in `my/` and run the tools in `tools/` without asking. A scheduled run that stops to ask for permission does nothing.

## Scheduling

Use Claude Code's own scheduler if your setup has one: it keeps the browser and connectors of your normal sessions. Otherwise use the operating system's scheduler with `claude -p`.

### With the built-in scheduler

Create a daily task in the repository folder with this prompt:

```text
job-daily
```

### Claude Code from the command line

```bash
claude -p "/job-daily" --permission-mode acceptEdits --allowedTools "Read,Write,Edit,Glob,Grep,WebSearch,WebFetch,Bash(python3 tools/*),Bash(pdftotext:*)"
```

Open the folder in Claude Code once and accept its trust prompt before scheduling: in a folder never opened that way, Claude Code ignores the list in `.claude/settings.json` and every command not named in `--allowedTools` waits for an approval that never comes. Add the names of your browser and mail tools to `--allowedTools` if you use them. Run the command by hand once and read the report before scheduling it.

### Putting it on a timer

macOS and Linux, every weekday at 09:00 (edit with `crontab -e`, one line):

```text
0 9 * * 1-5 cd /path/to/offerward && claude -p "/job-daily" --permission-mode acceptEdits --allowedTools "Read,Write,Edit,Glob,Grep,WebSearch,WebFetch,Bash(python3 tools/*),Bash(pdftotext:*)" >> my/log/schedule.log 2>&1
```

Windows: create a task in Task Scheduler that starts in the repository folder and runs the same command.

A timer has a bare environment. If the command works in your terminal and fails on the timer, use the full path to the `claude` program and check `my/log/schedule.log`.

## Reading the result

Each run writes `my/log/YYYY-MM-DD.md` and updates `my/state.md`. The first section is always **Needs you**: approvals, answers, a password or a code, a call to schedule. Open it once a day:

```text
job-status
```

## Keeping it safe

- **Limits.** The defaults are 10 applications, 10 messages and 15 connection requests a day. Lower is fine. Higher gets accounts restricted and helps nobody: ten precise applications beat a hundred. Email outreach has its own, stricter limits in `my/email/policy.json` ([email.md](email.md)), and its sending stays off until you enable it there.
- **Platforms watch for automation.** The agent reads pages one at a time and stops on any warning, verification step or CAPTCHA. If a platform asks you to verify, do it yourself and let the agent rest on that platform for the day. The risk to your account is yours; decide per platform whether the agent may act there or only read.
- **Messages.** Only templates you approved go out by themselves, each with a line written for that person. Every message sent is quoted in the report.
- **Mistakes.** At level 2, read the report every day for the first weeks. If something went out wrong, tell the agent; it records the rule and, if needed, drafts a correction to the recruiter.
- **Pausing.** Remove the scheduled task, or tell the agent "pause the automatic runs". Your data stays as it is.

## What it will not do on a schedule

Take a call, an interview or a test. Accept or decline an offer. Negotiate. Answer a recruiter's message. Register an account without you. These always come to you, prepared.
