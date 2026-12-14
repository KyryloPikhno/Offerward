# 12. Weekly review

Once a week, thirty minutes: the numbers, one to three changes, and how the person is holding up. Also when they ask "how am I doing", after two weeks with no replies, and at the decision points in `my/strategy.md`.

## 1. Clean the data

Run `python3 tools/tracker.py due`. Record every reply not yet in the tracker, close what has been silent past the limit as ghosted, and give every live process a next step and a date. A report on stale data misleads.

## 2. The report

```bash
python3 tools/metrics.py --weekly-target <number from my/strategy.md> --out my/reports/week-YYYY-MM-DD.md --html my/reports/dashboard.html
```

Walk them through it in their language, saying the numbers without softening or inflating them: activity against the plan; the funnel (applied, any reply, conversation, interview, offer) and where it narrows most; which channels turn into conversations; how long replies take and how many are still open; the top skip reasons; the report's own diagnosis. Set their numbers beside `reference/benchmarks.md` for scale, and say what those are: other people's funnels, mostly at US tech companies. Silence on most cold applications is the normal state of this market, and people need to hear that said with numbers. Below about 20 applications, draw no conclusions from rates.

## 3. Find the bottleneck

| What the numbers show | Most likely cause | Where to work |
|---|---|---|
| Few vacancies found, most skipped for one reason | The search aimed wrong, or a filter too strict | `my/search.json`, the platforms, the filter |
| Many applications, almost no replies | Targeting or CV: wrong level or market, a weak first third | `01-cv-review.md`, the scoring rules |
| Replies only through people and recruiters | The cold channel is weak for this profile | More outreach, a stronger profile, fewer cold applications |
| Conversations end after the first call | Pitch, pay expectations, location or authorization | The recruiter screen in `10-interviews.md`; `my/answers.md` |
| Interviews, no offers | A repeated weak spot in interviews | Debriefs, mock interviews on that spot |
| Offers below the minimum | Level or market mismatch | `04-strategy.md`: lanes, market, contract type |
| Activity below plan for two weeks | Time, energy or morale | Section 5 |
| Rejections and skips keep naming the same missing skill | A gap the market asks for | One course or small project with an end date; then Courses on the CV and Licenses & certifications on LinkedIn |

Read the last ten rejections and the last five debriefs before naming a cause.

## 4. One to three changes

Fewer changes, fully done. For each: what changes, in which file, and how next week will show whether it helped. For example: move ten applications a week from one-click applying to outreach; a new CV headline, comparing reply rates of the old and new version for three weeks; two more countries; one lane dropped. One change per channel at a time, or the numbers cannot tell what worked. Write the decisions into `my/strategy.md` and `my/rules.md`, and update `my/search.json` and the scoring rules if they are affected.

## 5. The person

Ask how they are, and listen to the answer. A search is months of silence and refusals, and it wears people down whatever their level. Name what is in their control (the weekly actions) and what is not (who answers). Keep the week bounded: fixed hours for the search, and days off from it. If the pace is unsustainable, lower the weekly numbers: a plan they keep beats a plan that looks good. Notice wins that are not offers: a reply, a good interview, a better story.

If they sound hopeless, exhausted or panicked about money, slow down and talk about that first. Suggest practical relief where it exists (unemployment support, part-time or contract work as a bridge) and encourage them to lean on people they trust. If they speak of harming themselves, urge them to contact a local crisis line or emergency services, and stay with the conversation.

## 6. Bigger turns

At a decision point with no progress (about 50 applications or six weeks without an interview), put the larger options on the table with their costs: a different lane, a wider geography, a lower level as a way in, contract work, a skill to add with a concrete plan and timeline (`reference/situations.md`). They choose; you rebuild the strategy around the choice.

## 7. Close

Save the review to `my/reports/week-YYYY-MM-DD.md` with the decisions at the top, update `my/state.md`, and tell them the plan for the coming week in five lines.
