# 05. Platforms

`my/platforms.md`: the short list of places worth this person's time, what each needs from them, and how you will read each one.

## 1. Build the list

Start from `reference/platforms.md`, a seed list that ages. Then search for this person's case, in the local language as well as English: the main boards for their profession in their target countries; boards for their field; remote boards, if they want remote; agencies that specialise in their role and market; communities where vacancies appear before they are posted (Slack and Discord groups, Telegram channels, associations, alumni groups, meetups); the careers pages in `my/targets.md`. Drop any platform without vacancies for this role and market from the last two weeks.

## 2. Rank

Keep 6 to 10. **A, daily:** the two or three where most matching vacancies appear. **B, twice a week:** aggregators, niche boards, target company pages. **C, occasionally:** communities and agencies. Twenty boards means none of them stays current.

## 3. Write `my/platforms.md`

| Platform | Rank | Why | Account needed | Their status | Alerts | How I read it |
|---|---|---|---|---|---|---|

"How I read it" is one of: their browser session, `tools/scan.py`, email alerts, or they paste it.

## 4. Registration

List what has to happen, in order, with direct links, under "Needs you" in `my/state.md`. With a browser and their approval for that platform, you open the sign-up page, fill in the fields from `my/profile.md`, upload the CV and set the preferences and alerts. They choose the password (or their password manager does), enter any code, pass any "are you human" check and accept the terms: these concern the security of their account and their own consent. Without a browser, you prepare everything and they paste it. Ask which email to register with; many people keep a separate one for a search.

For each profile, prepare the headline and summary in the length the platform allows, the skills, the expected pay in its format (a visible number filters offers in both directions, so set it deliberately), the CV version and the visibility settings. When they say it is done, check each profile you can see.

## 5. Alerts

Saved searches with email alerts on every A and B platform, using the titles and filters from `my/strategy.md`. Alerts catch vacancies in their first hours, when few have applied. With mail access, the daily search starts from these emails.

## 6. The scanner

Create `my/search.json` from `templates/search.example.json`: `title_any` and `title_none` for the lanes and the words that rule a title out; `location_any` and `location_none` for where they can work from; `boards` for the target companies whose careers pages run on Greenhouse, Lever, Ashby, SmartRecruiters or Recruitee (the address shows which, and the short name, as in `reference/platforms.md`); `feeds` for remote boards. Patterns are regular expressions: put `\b` around short words, written `\\bux\\b` in the JSON, or they match inside longer ones (`ux` inside `benelux`). Run `python3 tools/scan.py` once, check the result with them, and tune the patterns until the list is mostly relevant.

## 7. Recruiters

Recruiters who specialise in the role know vacancies before they are posted and choose whom to present. Find five to ten who post for the target role and market, and add them to `my/targets.md`. Connecting with them is part of `playbooks/08-outreach.md`.

Update `my/state.md`: stage 5 done, pending registrations under "Needs you". Next: `playbooks/06-search.md`; start with the platforms that are ready.
