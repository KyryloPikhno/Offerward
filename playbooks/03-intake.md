# 03. Intake

A complete picture of the person: what they want, what they will not accept, and the exact answers you may give on their behalf. Every later stage reads from what you write here.

## Before you ask

Fill `my/profile.md` with everything the CV, LinkedIn and the reviews already say: name, contacts, location, roles, dates, skills, languages, education, the target. If `my/cv/master.md` does not exist, extract the CV into it as plain facts. Then ask only what is still empty or contradictory, mostly what documents never show: pay, limits, notice period, work authorization. If the CV and LinkedIn disagree on a title, date or employer, list the differences and ask which is right.

## How to ask

Every question carries your best guess ("Target: Senior Data Analyst, remote in the EU. Right?") or a default ("Start: immediately?"), so most answers are a yes. Three rounds at most, five to eight questions each, one message per round, and the answers written to the files before the next round. "I don't know yet" is fine: mark it open and come back when a real form needs it.

**Round 1, the target.** Employed, between jobs or leaving soon, and how many months they can search without income. Why now, and what must be different. Target titles, two lanes at most. The level, and whether one step down or another title is fine. Industries and company types they want or refuse. Tools they want to use or will not. Proof a stranger can verify: portfolio, GitHub, publications, certificates, talks.

**Round 2, where and for how much.** Where they live and where they may legally work without sponsorship: citizenships and permits, with expiry dates. Remote, hybrid (which city, how many office days at most) or on-site. Relocation and its conditions. Time zones and travel. The money target and the lowest number they would accept: per year or month, gross or net, which currency. Their current pay is for your eyes only. Contract types, and whether the target differs per type. Notice period and earliest start. Languages: levels, which they can interview in, whether to skip vacancies written in others.

**Round 3, limits and how to work together.** The blacklist, no reasons needed. Processes in progress: who, which stage, which salary number they already gave, so you stay consistent. People who could refer them. The autonomy level from `CLAUDE.md`, default 1. Time per day for the search, and when they want your report. Sensitive form questions (gender, ethnicity, disability, veteran status): default "prefer not to say". Anything else no form will ask.

## Special cases

If any of these applies, read `reference/situations.md` and ask its questions in the same round: under two years of experience or a change of profession; a gap of more than six months; visa sponsorship or a temporary or humanitarian status; **two sets of facts** (two tax residencies, countries of residence or legal entities), each defined separately in `my/answers.md` with the rule for which vacancy gets which, never mixed in one application.

## Import the history

For each past application: `tracker.py add`, then `apply --date`, then `stage` or `close` as it stands, with approximate dates marked in the notes. Ask them to confirm the list. Old platforms keep history you cannot see, so every vacancy page is still checked for an "already applied" mark.

## Write the answer bank

Fill `my/answers.md` with ready answers to what forms ask most: contact details, location, work authorization, sponsorship, salary, notice period, years of experience (total and per main skill), languages, links, "how did you hear about us", relocation and travel, and a two-sentence "why this field". Every answer comes from what they said. List under **Always ask** what they want to decide each time.

## Confirm

One screen in their language, "Here is how I understood you": the target, the hard limits, the money, the blacklist, the autonomy level and the open questions. Apply their corrections to the files. Update `my/state.md`: stage 3 done. Next: `playbooks/04-strategy.md`.
