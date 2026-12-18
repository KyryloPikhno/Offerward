# Offerward

**Every step points toward the offer.**

Offerward is an AI job search agent built for [Claude Code](https://claude.com/claude-code). It works with you from the CV review to the signed offer: it reviews your CV and LinkedIn, plans the search, finds vacancies, applies with you, follows up, prepares you for interviews, weighs the offer, and shows you in numbers what is working.

Nothing to install: the instructions are Markdown, the tools are plain Python with no packages, and the whole project runs inside Claude Code — terminal, desktop app, web or IDE.

![The dashboard the agent builds from your tracker, shown here with invented data](docs/dashboard.png)

## Why Offerward

- **One agent for the whole search**, not a pile of disconnected tools: every stage reads and writes the same files, so nothing is asked twice and nothing is lost between sessions.
- **Built for Claude Code from the ground up**: the brief lives in `CLAUDE.md`, every command is a native skill, safe steps are pre-approved in `.claude/settings.json`, and the browser, web search and connectors of your session are put to work.
- **Honest by design.** It never invents a line of your experience, never submits without the approval you chose, and reports what failed as plainly as what worked.
- **Evidence over habit.** The strategy follows published funnel data (`reference/benchmarks.md`): referrals and recruiters convert far better than cold applying, so the agent measures every channel separately and spends your effort where your replies come from.
- **Your data stays yours.** Everything about you lives in the git-ignored `my/` folder on your machine; the only tool that touches the network reads public vacancy feeds and sends nothing about you.

## Quick start

1. Get this repository onto your machine and open the folder in Claude Code.
2. Accept the trust prompt (it activates the pre-approved permissions in `.claude/settings.json`).
3. Type:

   ```text
   start
   ```

The agent says in a few lines what it can do and asks which language you want and what you need: a CV review, a LinkedIn review, the whole job search, or something specific. Then it does exactly that. You can also just send your CV or your LinkedIn link.

Examples of how people use it:

- "review my CV" — paste or attach it, get a scored review and a corrected version with a clean PDF.
- "fix my LinkedIn" — with a browser connected, the agent reads your profile itself.
- "what are my chances for this vacancy" + a link — an honest verdict with the evidence shown.
- "I have an interview at Acme on Thursday" — research, likely questions, your stories, a mock interview.
- `/job-daily` — a whole day of the search in one go, ending with a short list of what needs you.

## What it does

| Stage | What you get |
|---|---|
| CV review | Checked against a clear standard: one or two pages, every key term at the top, courses by year. A score out of 100 that separates major problems from polish, the ten-second test, what works, the few changes that matter with the text before and after, the score after them, and the corrected CV in your own design, or in a clean one-column layout in a few colour variants if yours confuses application software. No questionnaire, no requests for numbers |
| LinkedIn review | The agent reads your profile and settings in your browser and checks them against the same kind of standard: a score out of 100 that separates major problems from polish, the photo and the ten-second test, what works, what to change with ready text, the score after the changes |
| Intake | Only if you are looking: short rounds of questions on what the documents cannot show, such as your limits and your pay. Asked once, saved, never asked again |
| Strategy | Your positioning in one sentence, a reality check against the market with sources, target companies, a weekly plan |
| Platforms | Where to look for your role and country, what you need to register for, alerts, a scanner for company career pages |
| Daily search | New vacancies found, filtered, scored and recorded, including the ones skipped and why |
| Applications | Forms read first, your questions asked in one message, answers written from your real experience, submission confirmed and logged |
| Outreach | Before each strong application: the recruiter, people on the team, anyone you know there. A draft for each, a referral request where it fits, follow-ups on time |
| Email outreach | A whole email channel through your own Gmail: companies found and ranked, only published addresses (each recorded with its source page), personalised emails with your approved CV attached, sending under a policy you control — disabled by default, with daily limits, duplicate protection, bounce handling and an audit log ([docs/email.md](docs/email.md)) |
| Chances | An honest verdict for one vacancy or the whole search: demand, fit, what your limits cost, what would raise the odds |
| Inbox | Replies sorted, the tracker updated, answers drafted, calls scheduled |
| Interviews | Company research, likely questions, your stories, mock interviews, a debrief after each one |
| Offer | Terms checked, options compared, a negotiation prepared, the search closed properly |
| Weekly review | Your funnel by channel, a diagnosis with the reasoning shown, one to three changes for next week |
| Add-ons | A few skills and tools from other projects that fit you, such as a browser server, Word and PDF skills, career-ops or ResumeSkills: checked, installed with your yes, and each fitted into a step of the search |

Each part works alone: you can come for one thing and leave with it.

## Commands

Type a command as a Claude Code slash command, or just say what you need in your own language.

| Command | What it does |
|---|---|
| `job-start` | Start the full job search, or continue it from where the last session stopped |
| `job-cv` | Review a CV or resume: a score, what works, what to change with the text ready, a clean PDF |
| `job-linkedin` | Review a LinkedIn profile, photo and settings: a score, what works, what to change, ready text |
| `job-chances` | Assess the chances honestly, for one vacancy or for the whole search, with the evidence shown |
| `job-strategy` | Set the positioning, check it against the market, pick target companies and a weekly plan |
| `job-platforms` | Choose the job platforms for this role and country, and list what to register for |
| `job-find` | Run the daily search: collect new vacancies, filter, score and record every decision |
| `job-apply` | Apply to a vacancy or to the shortlist: read the forms, ask once, submit, confirm, record |
| `job-outreach` | Find the right person and draft a referral request, a note to a recruiter or a follow-up |
| `job-email-setup` | Connect Gmail, write the email outreach policy, approve templates and attachments |
| `job-email-outreach` | Find companies and published addresses, write personalised emails, send under the policy, follow up |
| `job-inbox` | Go through replies and recruiter messages, update the tracker and draft the answers |
| `job-interview` | Prepare for an interview, run a mock interview, or debrief after one |
| `job-offer` | Check an offer, compare the options, prepare the negotiation and close the search |
| `job-review` | Show the numbers by channel, diagnose what is and is not working, agree on changes |
| `job-daily` | Do a whole day of the search in one go: replies, follow-ups, new vacancies, applications, report |
| `job-schedule` | Agree on the limits and approvals for unattended runs and set up the daily schedule |
| `job-skills` | Choose add-on skills and tools from other projects for this search, install them with approval, fit them in |
| `job-status` | Show in a few lines where the search stands and what is due today |
| `job-help` | List the commands and what each one does |

## Every day, by itself

Once the setup is done, the agent can run the whole day on a schedule: read replies, send follow-ups, find and score vacancies, apply, look for the recruiter and the people on the team, and leave you a short list of what needs you. You decide how far it goes: at the default level it prepares everything and waits for one yes; at the delegate level it submits applications whose answers you approved and sends messages from templates you approved. Setup and limits: [docs/automation.md](docs/automation.md).

## What it will not do

- **Invent anything about you.** Every line it writes comes from your CV or from what you tell it. When a form asks for experience you do not have, it says so and offers the closest real experience.
- **Send anything without your approval**, unless you choose to delegate that. Messages to people are always shown to you first.
- **Guess the answers that cannot be taken back.** Residency, work authorisation, salary, start date: it asks once and remembers.
- **Touch your passwords, CAPTCHAs, tests or live interviews.** It fills in sign-up forms and prepares everything else, then gives you a short list of what needs your hands.
- **Spam.** No bulk auto-applying, no mass messages, no tricks aimed at screening software.
- **Commit or push this repository.** You are the only one who runs git: the brief forbids it, `.claude/settings.json` denies the commands, and a hook catches wrapped forms of them.

You choose how much it does alone:

| Level | The agent | You |
|---|---|---|
| 0, prepare | Finds, scores, drafts | Submit everything yourself |
| 1, confirm (default) | Fills forms and prepares messages | Approve each batch |
| 2, delegate | Submits applications whose answers you already approved, sends messages from templates you approved | Approve other messages and anything new |

## The numbers

Every application, skip and message is recorded in a small CSV tracker. From it the agent reports:

- the funnel: applied, any reply, conversation, interview, offer
- each channel separately: one-click applications, company sites, referrals, outreach, recruiters who wrote first
- how long replies take and which applications have gone silent
- why vacancies were skipped
- a diagnosis in plain words, each finding with the numbers behind it

Try it on invented data before you have your own:

```bash
python3 examples/build_demo.py
```

```bash
JOBSEARCH_TODAY=2026-03-16 python3 tools/metrics.py --data examples/demo/tracker
```

## Why it works this way

The design follows the evidence in `reference/benchmarks.md`. In Ashby's data on more than 38 million applications, about 3% of cold applicants reached an interview, against about 25% of people a recruiter found and about 40% of people who were referred. So the agent treats cold applying as one channel out of four, puts real effort into your profile and into writing to people, and measures each channel so you can see where your own replies come from.

A sent application cannot be edited, so the agent reads every form before it types, asks before anything that cannot be undone, and reports only what it could confirm. [docs/rules.md](docs/rules.md) lists each rule with its reason.

## Your data

Everything about you is stored in the `my/` folder on your machine. Git tracks only Offerward's own files, so `my/`, anything else you put into the folder (a CV, a LinkedIn export, notes) and your personal Claude Code settings and add-ons stay out of every commit, even if you fork the repository and push it. The tools make no network calls except `tools/scan.py`, which reads public vacancy feeds and sends nothing about you.

`.claude/settings.json` lets a few safe actions run without a prompt, so a review does not stop halfway: web search and reading pages, the four tools in `tools/`, `pdftotext`, `pdfinfo`, `pdffonts` and `pdftohtml -stdout`, read-only checks of installed add-ons, and edits inside `my/`. Everything else still asks, and every git and gh write command is denied outright.

What Claude sends to Anthropic is governed by your Claude plan's terms. See [docs/privacy-and-safety.md](docs/privacy-and-safety.md).

## Architecture

Claude Code reads `CLAUDE.md` at the start of every session: the agent's standing brief with the rules, the stages and the command table. Each command is a native skill in `.claude/skills/`, generated from one list in `dev/build_commands.py`. The playbooks hold the step-by-step guides, the reference files the standards and evidence, and four small Python tools (standard library only, Python 3.9+) keep the tracker, the reports, the vacancy scanner and the CV builder deterministic.

```text
CLAUDE.md        the agent's standing brief
.claude/         settings, the git-blocking hook, one skill per command
playbooks/       one step-by-step guide per stage and per service
reference/       the CV and LinkedIn standards, scoring, red flags, benchmarks
docs/            setup, automation, privacy, the rules with their reasons
templates/       the files the agent fills for you
tools/           tracker, metrics, scanner, CV builder
examples/        invented data for trying the report
dev/             how to change your copy, and the command generator
my/              your private data (git-ignored)
```

The agent does more when it can do more. With a browser in your logged-in session it reads job boards as you and fills forms; [Claude in Chrome](docs/setup.md) or a browser MCP server with page search keeps that cheap. With mail access it finds replies. Without them it prepares everything and you click.

Run the tests:

```bash
python3 -m unittest discover -s tests
```

## Works with other projects

[career-ops](https://github.com/career-ops-hq/career-ops) and [ai-job-search](https://github.com/ai-job-search-dev/ai-job-search) are larger open-source projects with deep vacancy evaluation and CV generation; both stop before submitting. Offerward is aimed elsewhere: a guided path for one person from the first question to the offer, including the LinkedIn profile, outreach and applying with approval.

You do not have to choose. Type `job-skills` and Offerward looks at your search and your setup, suggests up to three add-ons from a checked list (`reference/skills.md`): browser servers, Anthropic's document skills, career-ops, ai-job-search, ResumeSkills, Resume-Matcher — reads each one before installing it with your yes, and writes down which step of the search each one serves. Offerward's rules apply to all of them: no invented facts, no bulk applying, nothing sent without your approval. Tools that apply in bulk or scrape LinkedIn are on the list too, with the reason they are not recommended.

## Changes

Offerward is a personal project, shared as it is. To adapt your own copy, start with [dev/README.md](dev/README.md).

