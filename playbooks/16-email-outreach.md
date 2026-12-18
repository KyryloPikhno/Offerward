# 16. Email outreach

Email puts the person in front of companies directly: applications to postings that ask for email, speculative notes to companies with no posting, and messages to recruiters who publish an address. It runs through `tools/mailer.py`, which enforces the person's policy in `my/email/policy.json`: who may be written to, how much per day, with which templates and attachments. Setup is `job-email-setup` and `docs/email.md`; this playbook is the loop itself.

Every rule in `CLAUDE.md` holds here, rule 7 above all: a message goes out only with the person's yes on the exact text, or as a template they approved for exactly this situation. The tool refuses to send anything that has neither.

## 0. Check the ground

`python3 tools/mailer.py status`. No workspace or an incomplete policy: offer `job-email-setup` and stop. Policy disabled: you may still discover, draft and queue; nothing will be sent, and the report says so. Anything `uncertain` in the outbox: `verify` it before any new send.

## 1. Find the companies

In order of worth:

1. **Postings that ask for email applications**: from the daily search (`playbooks/06-search.md`), scored 4 or 5, where the posting itself names an address.
2. **Target companies** from `my/strategy.md` and `my/targets.md` with relevant open roles.
3. **Companies like the targets, with no posting**: same stack, same market, hiring the role historically. Web search, the feeds in `tools/scan.py` output, their engineering blogs. Speculative mail is slow; a few at a time.

For each company: the official site, what they build, the stack if visible, and one specific thing worth mentioning. Rank by fit against `my/profile.md` exactly as in `playbooks/06-search.md`; the same filters apply (eligibility, location, contract, level, blacklist). Record the decision either way: a vacancy goes through `tracker.py add` or `skip` as usual.

## 2. Find the address, never guess it

Look only where the company itself publishes: the posting ("send your CV to..."), the careers page, the contact page, the site footer. A recruiter's address counts when they published it for applications. Record each find at once, with the page it came from:

```bash
python3 tools/mailer.py contacts add --email careers@acme.example --company "Acme" --category careers --source "https://acme.example/careers"
```

Categories: `careers`, `recruiting`, `hr`, `talent`, `posting` (the posting says to apply there), `general` (info@, allowed only if the policy says so), `personal` (an individual's address, off by default). The source link is required: it is the proof the address was published and the message is relevant to it — which is also what Canada's anti-spam law asks a sender to keep.

Never: pattern-guessed addresses (first.last@), addresses from harvester or "email finder" sites, third-party directories (consent can only come from a page the company or person published themselves), scraped lists, anything behind a login, personal addresses the person did not publish for this purpose. If a page says "no unsolicited email", suppress the domain and move on:

```bash
python3 tools/mailer.py suppress add acme.example --reason "site asks for no unsolicited email" --source "https://acme.example/contact"
```

Before drafting, check: `python3 tools/mailer.py contacts check --email ...` and `python3 tools/tracker.py check "<company>"`. The tool also refuses duplicates on its own, and at send time looks in the mailbox's Sent for mail the person sent by hand.

## 3. Write the email

From `templates/messages.md` ("Before applying, to the recruiter", "Specialist recruiter, no vacancy", "Target company, no vacancy", the application skeletons), rewritten for this recipient in the posting's language. The standing rules:

- Every fact from `my/cv/master.md`, `my/profile.md` or their own words. Nothing invented, nothing rounded up.
- One specific line about this company that could not be pasted elsewhere. If you cannot find one, do not write to them.
- The subject says plainly what it is ("Application: Front-End Engineer — {Name}"). No tricks, no fake "Re:", nothing misleading.
- Three to six sentences. Role, the one most relevant proof, why this company, what you ask (consider my CV / is the role open / fifteen minutes).
- Job search only. A line offering freelance or consulting services turns the email into commercial mail with different legal duties; it stays out.
- The CV is attached only when the kind calls for it (applications usually; speculative notes on request), and only an approved attachment key.

## 4. Queue, approve, send

Queue each draft; the tool runs every check (policy, duplicates, suppressions, limits, placeholders, injection). Draft files live in `my/drafts/`, never inside `my/email/`: that folder holds the person's approvals and the audit trail, and hand edits there rightly stop to ask.

```bash
python3 tools/mailer.py queue --kind application --to careers@acme.example --company "Acme" \
  --subject "Application: Front-End Engineer" --body-file my/drafts/acme.txt \
  --attach cv-main --app A012 --source "https://acme.example/jobs/12"
```

Then, by autonomy level:

- **Level 0 and 1:** show the person every queued email in full (`mailer.py show <op_id>`), batched in one message. After their yes on the exact text: `approve <op_id>`, then `send <op_id>`.
- **Level 2:** an email queued with `--template <id>` from the policy's `approved_templates` is already approved; `send --due` delivers everything approved, inside the daily limit. Anything not from a template still waits for their yes.

`send` reports what was delivered and what was refused, and why. **Sent means the tool confirmed it**: state `sent` with a Gmail id. An `uncertain` state is reported as unverified, never as sent; run `verify` (it asks Gmail whether the message is in Sent) and only `requeue` what verify proves missing. Never resend an uncertain email.

The tool logs every send in the tracker (`outreach.csv`, and the application's history when `--app` was given). A posting applied to by email also gets `tracker.py apply A0xx --channel email` once the send is confirmed.

## 5. Follow up

```bash
python3 tools/mailer.py followup due
```

It lists what has been silent past the policy's wait, checks for replies when it can read the mailbox, and holds back everything else. Draft each follow-up (the skeletons in `templates/messages.md`), then queue with `--follow-up-of <op_id>`; the tool keeps it in the same thread and enforces the ceiling (`followup.max`, default one). After the ceiling: silence, and the tracker closes the application on its own schedule.

Stopped for good, no exceptions: anyone who replied (answer them instead, `playbooks/09-inbox.md`), anyone who declined or asked to stop (`suppress add` at once, with the reason), any address that bounced (`mailer.py bounces` finds and blocks them).

## 6. Watch the health of the channel

Each run: `bounces` once a day, `log --today` into the report, and the reply rate per kind in the weekly review (`playbooks/12-review.md`; email rows carry channel `email`). More than one bounce in ten sends means the address-finding is sloppy: slow down and recheck sources. No replies after twenty sends means the text or the targeting is wrong: bring it to the weekly review, do not raise the volume. Quality over count, always: five emails with a real line about the company beat fifty from a skeleton.

## 7. Report

In the daily log and `my/state.md`: sent and confirmed (each with recipient and subject — at level 2, quote the full text of anything sent from a template), queued and waiting for whom, refused by the tool and why, uncertain and what verify said, bounces, follow-ups due tomorrow. Unverified is its own line, never mixed with sent.
