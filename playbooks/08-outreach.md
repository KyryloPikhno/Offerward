# 08. Outreach

Put the person in front of humans, because that is where the odds are: about 3% of cold applicants reach an interview, against about 25% of people a recruiter found and about 40% of referred ones (`reference/benchmarks.md`).

**Every message is approved by the person in its exact wording** before it goes out, unless it is a template they approved for that situation in `my/rules.md`. You find the people, draft the text and log the result. `templates/messages.md` holds skeletons: rewrite each one for the recipient.

## Who, in order of return

1. People they know at a hiring or target company: former colleagues, managers, classmates, clients. Ask for a referral or an introduction.
2. The hiring manager or a team member of a vacancy they just applied to.
3. The recruiter named on a vacancy, or the company's talent team.
4. Recruiters who specialise in the role and market, with or without a vacancy.
5. People at target companies with no vacancy today: slow, and it finds roles that are never posted.

## Before you apply

For a 4 or a 5, five to ten minutes before the application goes out:

1. **Someone they know:** the network in `my/profile.md` and, with a browser, the company's People tab for first-degree connections, former colleagues and classmates. If there is one, a referral request comes first.
2. **The recruiter:** often named on the posting; otherwise search "talent", "recruiter" or "people" in the People tab, filtered by the country of the role.
3. **The team:** one or two people who hold the target role or lead the team. Peers answer more often than executives.

| Situation | Move |
|---|---|
| They know someone | A referral request to that person |
| A recruiter is named | A note: "I'd like to apply for X, here is why I fit; is the role still open?" Then apply |
| Only team members found | One peer, one real question about the team or the role; ask about a referral only once a conversation has started |
| Nobody reachable | Apply, then try the recruiter again |

A stranger cannot vouch for someone they have never met: start a conversation first. One or two people per company, never the whole team. Never guess email addresses.

## What gets an answer

Short: a connection note is a few hundred characters, a message three to five sentences. One thing about them or their company that shows it is not a copy. One line on the person: role, level, the single most relevant proof. One question that takes 30 seconds to answer: "Are you the right person to ask about this role?" works, "Can you help me find a job?" does not. No CV in a first message unless asked, no life story, no flattery. In their voice: read two or three things they wrote and match the tone.

## The situations

- **A referral from someone they know:** the vacancy link, two lines on why they fit, the CV, and a way out ("no worries if you'd rather not"). Many companies pay referral bonuses, so it is not only a favour.
- **After applying,** the same day or the next, to the recruiter or manager: "I applied for X; here is the one thing that makes me relevant. Happy to share more."
- **A follow-up on silence:** once, six to eight days after applying, to a person, or as a reply to the confirmation email: still interested, plus one strong fact. One last nudge a week later, then the tracker closes it. Earlier than five days reads as impatient.
- **A specialist recruiter, no vacancy:** who they are in one line, what they look for, where, at what level, from when; does the recruiter cover such roles?
- **A target company, no vacancy:** never ask for a job. Ask a real question about their work or offer something useful; if a conversation starts, ask for fifteen minutes. This takes weeks: run a few at a time.
- **After a conversation:** a thank-you the same day with one specific point from it (`playbooks/10-interviews.md`).
- **A LinkedIn recommendation:** from two or three people who saw their work up close, with bullet points to make writing it easy.

## Sending without asking

At autonomy level 2, a template recorded in `my/rules.md` under "Approved message templates" may go out by itself in exactly the situation it names, with the bracketed parts filled from real facts. Still write one specific line about the recipient or the company, and if you cannot find anything specific, do not send. Stay inside the daily limits in `my/profile.md`; never the same person twice from a template, never more than two people at one company. Log it at once and list every sent message with its full text in the daily report. A reply from a human is never answered from a template.

## Limits

At most 10 to 15 new connection requests a day, always with a note: LinkedIn caps invitations and restricts accounts that send many unanswered ones. Never the same text to several people at one company; they compare. Never two channels on the same day. One follow-up, one last nudge, then silence. No automation tools on their account.

## Log everything

```bash
python3 tools/tracker.py contact add --company "..." --person "..." --person-role "Engineering Manager" --platform linkedin --kind message --app A0xx
```

```bash
python3 tools/tracker.py contact reply --person "..." --result call
```

Kinds: `connect-note`, `message`, `email`, `referral-ask`, `follow-up`, `thank-you`. An application that came out of a conversation gets the channel `referral` or `outreach`, so the report shows what messages are worth. A follow-up on an application also gets `tracker.py followup A0xx`.

Each week, read `tracker.py contact list`: who answered, who is due one nudge, which kind of message gets replies. Keep what works. Five careful messages beat twenty pasted ones.
