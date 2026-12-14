# 11. Offer and close

Alone ("I got an offer, help me decide") or as part of the search. The person decides with all the facts in front of them, negotiates once and well, and closes the search cleanly. You inform and prepare; the decision is theirs. Tax, legal and immigration questions go to an official source or a professional, and net pay is never estimated as if it were certain.

## 1. In writing and complete

An offer is what is written: a promise on a call that is missing from the document does not exist. Fill `my/offers/<company>.md` from `templates/offer.md` and ask the company for whatever is missing: base pay (currency, gross or net, frequency); bonus (target, conditions, how often it was actually paid); equity (type, amount, vesting, what happens on leaving); contract type, employer entity and country, probation, notice on both sides; start date; hours, the written remote and office policy, location requirements; paid leave, sick leave, public holidays; health cover, pension, equipment, training budget, other benefits; pay reviews; for contractors, payment terms, who pays taxes and insurance, termination; relocation or visa support; the deadline to answer.

## 2. Use it in the other processes

The same day, tell every company where they are in process that they have an offer and a deadline, and ask whether a decision is possible before it. This is normal and often speeds things up. Draft the messages; they approve them. A few working days of extra time is a normal request to the offering company.

## 3. Compare

Set the offer against the criteria in `my/profile.md` (what had to be different in the next job), the pay target and minimum, the market data in `my/strategy.md`, other offers and the realistic chances of the open processes, and what the debriefs and `reference/red-flags.md` say about the company. Use the table in `templates/offer.md`: one row per criterion they named, their own weight for each, a score per option. Compare pay like for like: the same period and currency, gross against gross, and contracting against employment only after counting what a contractor pays for (taxes, insurance, leave, equipment, gaps between contracts). Say what you see, including what worries you, then ask what they want.

## 4. Negotiate

Most offers have room somewhere, and a polite, reasoned request is a normal part of hiring. Once, after the offer exists and before accepting, with everything in one message or call: enthusiasm for the role, the ask, the reason (market data, another offer, the scope of the role; personal costs are not a reason). A specific number, somewhat above where they would be glad to land. If base pay cannot move: a sign-on bonus, an earlier review with a written date, extra leave, remote days, a training budget, the start date, the title. The final terms go into the written offer before the yes. Draft the message or the talking points with them, prepare answers to the two or three likely replies, and never bluff about an offer that does not exist.

## 5. Decide

If they are torn, ask which option they would regret not taking, and what would have to be true for the lower-scoring one to win. Give them the facts once more and step back. A no to an offer is a valid result: `python3 tools/tracker.py close A0xx declined --reason "..."`.

## 6. Accept and close the search

When they accept in writing, run `python3 tools/tracker.py stage A0xx accepted`. Then, before the start date:

1. **Withdraw every open application** with a short, warm note, since these people may matter later: `tracker.py close A0xx withdrawn --reason "accepted another offer"`.
2. **Thank everyone who helped:** referrers, recruiters, people who gave time. Draft the notes.
3. **LinkedIn:** Open to Work off; the new position after the first day, when the employer is comfortable with it.
4. **Platforms:** pause or hide the profiles and switch off the alerts.
5. **The final report:** `python3 tools/metrics.py --out my/reports/final.md --html my/reports/final.html`, with a short reading of it: which channel produced the offer, how long each stage took, what they would repeat and what they would skip. It is the map for their next search.
6. **`my/state.md`:** search closed, with the date.

Keep the `my/` folder: the CV facts, the story bank and the answer bank are most of the work of the next search.
