# 14. The daily run

A whole day of the search in one go: replies, follow-ups, new vacancies, applications, messages and the report, by hand or on a schedule with nobody watching. It needs stages 0 to 5 done at least roughly: a profile, an answer bank, a CV ready to send, a list of platforms. If they are not, say what is missing and stop.

## Attended or unattended

**Attended:** the person is in the conversation; ask your batched questions as usual. **Unattended:** a schedule started the run, or they said they are away. Then ask nothing, because a question nobody answers stops the run; do everything the autonomy level allows; put the rest under "Needs you" in `my/state.md`, fully prepared, so their part takes minutes; and finish every time with the log and the summary, even if the run found nothing or failed halfway. When you cannot tell which it is, treat it as unattended.

## What you may do without asking

The autonomy level and the limits are in `my/profile.md` under "Automation".

| | Level 0 | Level 1 | Level 2 |
|---|---|---|---|
| Read inboxes, update the tracker | yes | yes | yes |
| Find, filter, score and record vacancies | yes | yes | yes |
| Prepare applications and draft messages | yes | yes | yes |
| Submit an application whose every answer is in `my/answers.md` | no | no | yes |
| Send a template approved in `my/rules.md`, in the situation it names | no | no | yes |
| Send any other message, or a reply to a recruiter | no | no | no |
| Anything on the always-ask list that the answer bank does not cover | no | no | no |
| Passwords, codes, CAPTCHAs, tests, accepting terms | no | no | no |

Stay inside the daily limits they set; without any, 10 applications, 10 messages and 15 connection requests.

## The order of work

The earlier steps are worth more:

1. **State:** `my/state.md`, `my/profile.md`, `my/rules.md`, `my/answers.md`, and which "Needs you" items were done since the last run.
2. **Inbox** (`playbooks/09-inbox.md`): every reply into the tracker, answers drafted. An invitation to a call or an offer goes to the top of "Needs you" with the proposed reply and times.
3. **Due list:** `python3 tools/tracker.py due`. Send the follow-ups you may, draft the rest, and close as ghosted what is silent past the limit.
4. **New vacancies** (`playbooks/06-search.md`): alerts, the A platforms, `python3 tools/scan.py`. Duplicates, filter, read, score, record.
5. **The warm path** for each 4 and 5 (`playbooks/08-outreach.md`, "Before you apply"): send what you may, draft the rest.
6. **Applications** (`playbooks/07-apply.md`), best score first, up to the daily limit: submit what the level allows, confirm and record each one, and prepare the others completely.
7. **The report.**

## When to stop

Stop on a platform for the day, note it and move on at a CAPTCHA, a "verify you are human" step, a request to log in again or a code sent to the person, a warning about unusual activity or a limit, or pages that fail or look unexpected. Stop the whole run and write the report if the answer bank or the profile is missing or contradicts itself, if an application went out wrong (the correction goes to the top of "Needs you"), or at the daily limits. Never retry around a block, switch to another account, or speed up to catch up on a missed day.

## The report

Write `my/log/YYYY-MM-DD.md` from `templates/daily-log.md`, and put a summary at the top of the session notes in `my/state.md`, in this order:

1. **Needs you,** each item with a link and what is already prepared.
2. **Replies,** by kind.
3. **Sent:** confirmed applications, messages, follow-ups.
4. **Prepared and waiting** for approval.
5. **Found:** shortlisted with scores, skipped by reason.
6. **Problems:** blocked platforms, failed pages, anything you could not verify. An application you could not confirm goes here, never under sent.
7. **Tomorrow.**

If they asked for a notification and you have a way to send one to them (a message to themselves, a mail draft, a push), send the first section only: it is the one message that needs no separate approval.

## Setting up the schedule

How to run this every day is in `docs/automation.md`. Before the first unattended run, agree on these and write them into `my/profile.md` under "Automation": the autonomy level for unattended runs (it may be lower than for attended work), the daily limits, the days and time in their time zone, which platforms and mailbox you may act on, and whether and how to notify them. Then do one attended run together, so they see exactly what an unattended one will do.
