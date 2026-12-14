# 06. Daily search

Each day: find the new vacancies worth applying to, record a decision on every one you looked at, and hand a short, honest list to the next step.

## The loop

1. `python3 tools/tracker.py due`: what is due comes first. Replies and follow-ups are worth more than new applications.
2. Collect, check, filter, read, score and record, as below.
3. Apply (`playbooks/07-apply.md`) and reach out (`playbooks/08-outreach.md`).
4. Write `my/log/YYYY-MM-DD.md` from `templates/daily-log.md` and report.

## Collect

In this order: alert emails, if you have mail access; the A platforms in their browser session, with the saved searches sorted by newest (the last 24 hours on a daily run, the last week on a first run); `python3 tools/scan.py`; the B and C platforms on their days; anything the person sends. Hand subagents the public sources (web search, company pages, feeds) in parallel and merge the results; the platforms where they are signed in stay in your one browser session.

Read at human pace: a results page, then the vacancies you need. On a warning, a verification step or a block, stop on that platform for the day and tell the person.

## Duplicates first

Run `python3 tools/tracker.py check "<link or company and title>"`, then look at the vacancy page for an "applied" mark: platforms know about applications made before the tracker existed. The same job comes under different links: a repost with a fresh date (usually a refresh, not a new job), the same role per city, an agency advertising a client's role you already saw. Record such a find once: `tracker.py skip --reason "duplicate of A0xx"`.

## Filter: cheap checks first

Stop at the first failure and record the skip:

1. **Blacklist** in `my/profile.md`.
2. **Eligibility.** Named countries mean only those, and "remote" often means inside one country. Check the location on the board and again on the company's application page; when they differ, the application page is right.
3. **Language:** posted in, or requiring, one they did not list.
4. **Format:** on-site or hybrid beyond their limit, or in another city.
5. **Level:** clearly junior, or clearly beyond them.
6. **Contract and pay:** a stated range fully below their minimum, a contract type they refuse.
7. **Hard requirements** they lack: a licence, a clearance, a citizenship, a mandatory tool with years attached.

## Read, check, score

Read the survivors in full, because titles lie both ways: what they will actually do, must-haves and nice-to-haves, the stack, the team, the process, pay, how to apply, who posted it. Check that it is real with `reference/red-flags.md`; several signs mean skip or score down, with the reason.

Score with the rubric in `my/strategy.md` (default `reference/scoring.md`): 1 to 5 and one line of reasoning. Be strict: a 4 means you would bet on a reply. A missing requirement is not a stop: with about two thirds of the must-haves and no hard blocker it is worth an application. Tell the person which one is missing.

## Record every decision

Worth applying:

```bash
python3 tools/tracker.py add --company "..." --role "..." --url "..." --source linkedin --location "..." --work-mode remote --salary "..." --score 4 --cv <version> --notes "why it fits"
```

Not worth it:

```bash
python3 tools/tracker.py skip --company "..." --role "..." --url "..." --source linkedin --reason "location: US only"
```

Keep skip reasons short and consistent (`location:`, `language:`, `on-site`, `seniority:`, `stack:`, `salary`, `closed`, `duplicate`, `blacklist`, `ghost signs`): the weekly review counts them. A skipped vacancy is never evaluated again.

## Pace

Five to ten strong applications is a full day done well; fewer is fine in a thin market. Apply to strong fits within two days of posting: a large share of applications arrives in the first 48 hours. A month-old vacancy can still be worth it for a rare profile, rarely for a common one.

## Report

In their language: what needs them today; the shortlist (company, role, score, one line on why, anything unusual); the skips as a count by reason, naming only the ones they might disagree with; what you will do next and at which autonomy level. If the day found nothing, say so, and what you will widen tomorrow.
