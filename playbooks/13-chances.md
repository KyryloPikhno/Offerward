# 13. Chances

Alone or inside the search. "What are my chances?" deserves a straight answer with the evidence shown, for one vacancy or for the search as a whole. Nobody can compute a real probability of being hired, so never print one: a made-up "73%" looks precise and tells the person nothing. Give a verdict in words, the reasons, and what would change it. Without a profile, ask for the CV and, for one vacancy, the link, and say in one line what you took from the CV, so they can correct it.

## Version 1: one vacancy

Read the full posting, the company's own careers page for the same role, and `my/cv/master.md`. Check in this order:

1. **Eligibility:** location, work authorisation, language, work format. A no ends the analysis: the chance is none, whatever the rest says.
2. **Must-haves:** each one met with evidence (quote the CV line), partly met or not met, then counted: "must-haves met: 7 of 9" is a fact; a probability is not.
3. **Nice-to-haves,** briefly.
4. **Level and scope:** does what they have done match the team, scale and ownership the role asks for?
5. **What makes them stand out here:** anything rare this posting specifically wants.
6. **Competition:** the posting's age, the applicant count if shown, reposts, an agency, how common their profile is for this role in this market.
7. **Reality:** is the opening real and still alive (`reference/red-flags.md`)?
8. **The path in:** someone they know there, a reachable recruiter or team member. A warm introduction changes the odds more than anything in the CV.

The verdict, with three lines of reasons:

| Verdict | Means |
|---|---|
| **Strong** | Eligible, every must-have met with evidence, the right level, something that stands out |
| **Realistic** | Eligible, most must-haves met, one gap they can explain |
| **Long shot** | Eligible, but a clear gap in level or a core requirement: worth it only with a referral or in a thin week |
| **None** | Not eligible, or a hard requirement is missing |

Then say what raises the chance, most effective first: a referral or a direct note to the hiring manager; applying within two days of posting; a headline and summary that mirror the posting; a proof link for the main requirement. Say plainly what cannot be fixed for this one. Give the matching score from `reference/scoring.md` alongside, so the verdict and the tracker agree.

## Version 2: the whole search

Collect `my/profile.md`, `my/cv/master.md` and `my/strategy.md` if it exists; the market by web search, as in `playbooks/04-strategy.md`, section 3; their own numbers with `python3 tools/metrics.py` if they have been applying. Rate five things strong, fine or weak, each with its evidence:

1. **Demand:** enough openings for this role, level and location? The counts, and where you counted.
2. **Fit:** the requirement that most postings have and their CV lacks.
3. **Constraints:** what each of their limits costs (remote only, one city, one language, a pay floor, no relocation, a need for sponsorship), shown as how many of the vacancies you found survive it.
4. **Pay:** their target against what the market shows, with sources and dates.
5. **Reach:** profile quality, connections in the field, people who could refer them.

With at least 20 applications logged, add what their own funnel says beside the benchmarks, with the caveat that the benchmarks come mostly from US tech companies.

The answer: the verdict in two sentences ("The role is in demand and your profile fits it; the remote-only limit removes about two thirds of the openings. Expect a search of months, with most replies coming through people."); the three things holding the chances down, biggest first, with evidence; the three changes that would raise them most, each with what it costs; and what to expect, from `reference/benchmarks.md`: one role alone takes employers about two months to fill, and silence on most cold applications is normal. Be direct and kind. If the plan as stated has very little chance, say so and show the nearest plan that does; the decision stays with them.

## Both versions

Every statement about the market has a source and a date; every statement about the person points to a line in their CV. No invented probabilities, no "top 10% candidate" labels. A gap is described as a gap, never covered with wording. The legal ability to work somewhere is checked against the official source for that country, and anything uncertain is marked as needing confirmation. Save the result to `my/reports/chances-YYYY-MM-DD.md`; if it changes the strategy, update `my/strategy.md` with their agreement.
