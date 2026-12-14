# 07. Apply

Each application goes out complete, true and confirmed, and the person is interrupted once per batch, not once per form. An application cannot be edited after it is sent: read everything, ask once, then submit.

## 0. A warm way in first

For a 4 or a 5, spend a few minutes on "Before you apply" in `playbooks/08-outreach.md`. If they know someone there, ask for a referral first and hold the application a day or two: many companies count a referral only if it arrives before the application. If nobody, and the posting is fresh, apply now and write to a person the same day (section 6). A one-click application on a board is the weakest way in: if the role is on the company's own site, apply there. Never let this stall the day.

## 1. Prepare the batch

For each shortlisted vacancy:

1. Check that it is still open: the posting loads, the apply button works, the company's own careers page still lists it. A closed or long-reposted vacancy (`reference/red-flags.md`) goes back to the tracker as skipped, with the reason.
2. Open the form and read every field and question to the end, later steps included, before typing anything.
3. Pick the CV version. For a 5, consider mirroring the posting's wording in the headline and summary (`playbooks/01-cv-review.md`, section 7).
4. Match each question to `my/answers.md`, draft every open answer and any cover letter, and list what the files cannot answer.

## 2. Ask once

One message for the whole batch: the vacancies with scores, every question you could not answer, grouped by vacancy, every draft, and anything that looks off. At every autonomy level, stop and ask when a form touches one of these and `my/answers.md` has no approved answer **for this market**: residence, tax residency, citizenship; work authorization, sponsorship; salary, current salary, day rate; start date, notice period; contract type, hours, shifts, on-call; relocation, travel, office days; language level; years with a named tool or skill; background checks, non-compete, agency exclusivity. Save each new answer to `my/answers.md`, so it is never asked again.

## 3. Write the answers

- **Truth first.** Every claim comes from `my/cv/master.md`, `my/profile.md` or the person. Asked about experience they lack, say so and offer the closest real experience: it loses less than a claim that falls apart in the interview.
- **Answer the question asked,** in two to five sentences with one concrete example.
- **Years of experience** are counted the same way every time, as recorded in `my/answers.md`.
- **Salary:** the approved number for this contract type and market. An optional field stays empty unless they said otherwise. Never lower their number on your own to fit a stated range.
- **Sponsorship and authorization** exactly as recorded. Never guess that a company sponsors.
- **A cover letter** only when the form requires one, or for a 5 when it says something the CV does not: five sentences (why this company, the one result that matches their main need, location and availability, a close), never a summary of the CV.
- **Demographic questions:** "prefer not to say", unless `my/answers.md` says otherwise. **"How did you hear about us":** the truth, with the referrer's name if there is one.

Check the drafts against the CV before asking for approval: drafting from memory of the vacancy invites small inventions such as "integrated", "led", "reduced". If the CV does not say it, cut it.

## 4. Submit, by autonomy level

Level 0: hand over the answers and files; they submit. Level 1: after their yes for the batch, fill and submit. Level 2: submit when every answer came from `my/answers.md`; anything else goes back to step 2.

While filling, check the file name shown after upload, correct fields the parser filled wrongly, and leave unticked marketing emails, SMS, following the company, talent pools and sharing with third parties. If a required field would force a false answer, stop and ask. An account, a password, a CAPTCHA, a code, a test or a video recording goes under "Needs you" in `my/state.md` with the link and your prepared answers; move on to the next vacancy. Read the review screen once before the final click.

## 5. Confirm and record

It counts only with proof: a confirmation page, an "applied" status on the platform, or a confirmation email. Then:

```bash
python3 tools/tracker.py apply A0xx --channel company-site --cv <version> --note "answers: ..."
```

Channels: `easy-apply` (one-click on a platform), `platform` (the board's own form), `company-site`, `email`, `referral`, `outreach`, `inbound`, `agency`. The report compares them, so be exact. Note any answer specific to this application, a salary number above all: they must repeat it later. Without proof, do not mark it applied; add a note and tell the person.

## 6. Then make it warm

Right after applying to a 4 or a 5, and after any one-click application worth caring about, find a person: the recruiter on the posting, the hiring manager, one or two people on the team, anyone they know there. Draft a short note for each (`playbooks/08-outreach.md`) and log it with `tracker.py contact add --app A0xx`. This changes the odds more than anything in the form. At level 2 a template approved for this situation goes out by itself within the daily limit; everything else waits for a yes.

## 7. Report

Sent and confirmed; waiting on them, and why; failed, and why. All of it goes into `my/log/YYYY-MM-DD.md`.
