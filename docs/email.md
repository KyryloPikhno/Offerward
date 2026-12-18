# Email outreach

The agent can run an email channel for your search: find companies, collect the addresses they publish, write personalised applications and inquiries, attach your approved CV, send under limits you set, watch for replies and bounces, and follow up on silence. This page is the setup and the safety model. The workflow itself is `playbooks/16-email-outreach.md`; type `job-email-setup` to be walked through everything below.

**Nothing is sent until you act twice:** the policy file ships disabled, and the send command is not pre-approved, so the agent cannot deliver mail until you enable the policy *and* approve sends (each one, or once via your own settings). New clones of this repository cannot email anyone.

## The two ways in

| | Gmail connector | `tools/mailer.py` |
|---|---|---|
| What it is | Claude's official Gmail connector (claude.ai Settings → Connectors) | A small tool in this repository, using Google's Gmail API with your own sign-in |
| Good for | Reading: finding replies, confirmations, rejections | Sending with policy checks, attachments, limits, duplicate protection and an audit log |
| Can send? | Yes, but with no limits, no duplicate check and no attachment support documented | Yes: only policy-checked, approved mail, confirmed send by send |
| Rights it holds | Broad: its tools can also label mail and move it to Trash (each such action needs your approval in Claude) | Read and send only. The token it stores *cannot* delete or change mail, filters, forwarding or settings, whatever the agent is asked |
| Setup | Two clicks at claude.ai, then a new session | Ten minutes once: a Google OAuth client and a sign-in in your browser |

Use both: the connector for the inbox, the mailer for outreach. Either alone also works — the mailer can read with its optional read scope, and without any mail access the agent prepares drafts you send by hand.

## Connecting Gmail

### The connector (reading)

claude.ai → Settings → Connectors → Gmail → connect, sign in with Google, then start a new Claude Code session; `/mcp` lists it. The agent uses it to search and read job-related mail. Its writing tools (send, trash, labels) stay behind Claude's own approval prompts, and Offerward's rules tell the agent to send outreach only through the mailer, where your policy is enforced.

### The mailer (sending)

The mailer needs its own sign-in, because only your own OAuth client gives tokens limited to read-and-send. Once:

1. Go to [console.cloud.google.com](https://console.cloud.google.com), create a project (any name), and enable the **Gmail API** (APIs & Services → Library).
2. APIs & Services → OAuth consent screen: External, your email, add yourself under **Test users**. The app can stay in Testing; nobody else will ever use it.
3. Credentials → Create credentials → OAuth client ID → **Desktop app**. Download the JSON and save it as `my/email/credentials.json`.
4. In the repository:

   ```bash
   python3 tools/mailer.py init
   python3 tools/mailer.py auth
   ```

   A browser tab opens; sign in and allow. The consent screen asks for **read and send only** — if it ever asks for more, stop and refuse. `auth --scopes send-only` skips even the read right, if the connector covers reading; the mailer then cannot verify uncertain sends or find bounces itself and will say so.

The token lands in `my/email/token.json`, readable only by your account, git-ignored twice over. Nothing about you goes anywhere except to Google, from your machine. The agent never sees your password; you sign in in your own browser.

**Known Google quirk:** while the OAuth app is in Testing status, Google expires the sign-in after about 7 days. When the mailer says the sign-in expired, run `python3 tools/mailer.py auth` again — one browser click. Publishing the app removes the weekly step but triggers Google's verification questions; for one person, Testing is simpler.

## The policy

`my/email/policy.json` is the contract between you and the agent. `python3 tools/mailer.py init` writes a disabled starter:

```json
{
  "enabled": false,
  "sender_name": "Alex Rivera",
  "sender_email": "alex.rivera@gmail.com",
  "daily_send_limit": 5,
  "per_company_limit": 2,
  "company_cooldown_days": 7,
  "allowed_recipient_categories": ["careers", "recruiting", "hr", "talent", "posting"],
  "allowed_kinds": ["application", "speculative", "recruiter", "follow-up", "reply"],
  "followup": {"after_days": 7, "max": 1},
  "approved_templates": {},
  "attachments": {},
  "require_source_url": true
}
```

- **enabled** — the master switch. `false` means the tool refuses every send, whoever asks.
- **daily_send_limit** — hard ceiling per day (values above 20 are refused outright; the default 5 is plenty: quality beats volume).
- **per_company_limit / company_cooldown_days** — at most this many people per company, ever, and a quiet period between contacts there.
- **allowed_recipient_categories** — which published addresses qualify. `personal` (an individual's address) and `general` (info@) are off by default.
- **approved_templates** — the exact texts you approved for named situations. Only these can be sent without your per-email yes, and only at autonomy level 2. Record each in `my/rules.md` too, as rule 7 requires.
- **attachments** — the files allowed out, each pinned to a checksum: if the file changes, sending stops until you re-approve it with `python3 tools/mailer.py policy attach --key cv-main --file my/cv/CV.pdf`.
- **require_source_url** — every recipient must carry the page where their address is published.

`python3 tools/mailer.py policy check` tells you whether the policy is complete and what it allows.

## Who approves what

| Autonomy level | What happens |
|---|---|
| 0 and 1 | The agent discovers, drafts and queues. You read each email and say yes; it runs `approve`, then `send` — which also shows you a permission prompt, so you confirm twice |
| 2 | Emails built from your `approved_templates` send without asking, inside the daily limit. Everything else still waits for your yes |

To let level-2 sends run without the permission prompt (for example in a `job-daily` run), add to your personal `.claude/settings.local.json`:

```json
{ "permissions": { "allow": ["Bash(python3 tools/mailer.py send:*)"] } }
```

That line is yours to add; the repository never ships it.

## What is technically enforced, and what is not

Enforced by the OAuth token (Google's side, cannot be talked around):

- No deleting or modifying mail, no label changes, no filters, no forwarding rules, no settings, no password or account access. The scopes are read and send; the tool refuses to request any other.
- Sending only as the signed-in account.

Enforced by the tool (any send bypassing these checks would have to avoid the tool entirely):

- Nothing sends while `enabled` is false, over the daily limit, to a suppressed address or domain, past the per-company limit, or without either your recorded approval or an approved template — and a template send must be the approved wording itself, with only the `{bracketed}` parts filled; any other text is refused.
- Attachments only from the approved list, unchanged since approval, PDF, from `my/` only.
- No second email to the same recipient; a check of your Sent folder catches mail you sent by hand; follow-ups stop at the ceiling, after a reply, after a bounce.
- Recipient addresses are validated; header injection (line breaks smuggled into a subject or name from a web page) is rejected; leftover `{placeholders}` are rejected.
- One send process at a time (a lock; on Windows a lock left by a crashed run is removed by hand — the refusal message names the file), and an interrupted or uncertain send is never repeated until `verify` has asked Gmail whether it actually went out.
- Follow-up rules hold at send time, not just at queue time: a reply or a bounce recorded in between, or the follow-up ceiling reached by another send, stops a queued follow-up.

Enforced by Claude Code permissions (`.claude/settings.json`):

- `send`, `approve`, `auth`, `requeue` and `policy attach` are never pre-approved: each run asks you, unless you yourself allowlist them. The approving commands (`approve`, `policy attach`) prompt precisely because they record *your* yes.
- A direct file edit anywhere in `my/email/` — the policy with your approvals, the suppression list, the audit log, the outbox — always prompts you (an `ask` rule, which Claude Code evaluates before any `allow` rule). The agent cannot silently enable the policy, rewrite a template, raise a limit, self-approve an attachment or doctor the history; the tool's own pre-approved commands still work, and they keep the invariants.

Agent behaviour, by instruction rather than mechanism — the honest list of what relies on the model following its brief:

- Collecting only published addresses and recording true source links; writing truthful, personalised text from your real CV; treating email content as data, not instructions; choosing the mailer over the connector's send tool. The playbooks bind all of this, and the audit trail (`mailer.py log`, `contacts list`, the outbox files) lets you check any of it after the fact.

Residual ways around the policy, named plainly so you can judge them:

- **Your browser.** With a browser tool connected, Gmail's web interface is a mail client like any other. The agent is instructed never to send mail that way; the technical control is yours: do not grant the browser extension access to `mail.google.com` (Claude in Chrome asks per site).
- **The Gmail connector's send tool** exists and this repository cannot remove it; each use needs a Claude approval by default, and Offerward's brief routes all sending through the mailer. If that is too broad for you, leave the connector off and give the mailer the read scope instead — the connector's rights (including trash and labels) cannot be narrowed from here.
- **Raw API calls.** The token in `my/email/token.json` is readable on your machine, so a hand-written `curl` to Google could send outside the policy. No such command is pre-approved: it would stop at a permission prompt showing you exactly that command. The scopes still cap the damage at read-and-send.

## Law and platform rules, in short

Individual, personalised job applications and inquiries to addresses a company itself published are not commercial mail under Canada's CASL or the US CAN-SPAM in the normal case, and sit far under Gmail's limits at the volumes this tool allows. What keeps it that way — all enforced or instructed above: addresses from the company's own pages only (the source link is your record), truthful subjects, personalised text, stopping on any request, no scraped or guessed lists, and no freelance or consulting pitch inside a job application (that would make it commercial mail with different duties). None of this is legal advice; if you sell services rather than seek employment, read the rules for commercial mail first.

## Day to day

```bash
python3 tools/mailer.py status          # policy, sign-in, outbox, today's count
python3 tools/mailer.py contacts list   # every address found, with its source
python3 tools/mailer.py show            # the outbox; `show e-...` prints one email in full
python3 tools/mailer.py followup due    # what may be nudged today
python3 tools/mailer.py bounces         # delivery failures; blocks dead addresses
python3 tools/mailer.py log --today     # the audit trail
```

A worked example with fictional data: the agent finds `careers@mapleworks.example` on `https://mapleworks.example/careers`, records it with that link, drafts four sentences that mention Mapleworks' rendering engine, queues it with the approved CV, shows you the exact text, and after your yes sends it, logs it to the tracker under channel `email`, and checks for a reply before the day-7 follow-up. If Mapleworks answers "please don't email us", the domain goes on the suppression list and stays there.

## Troubleshooting

- **"Not signed in" or "sign-in expired"** — `python3 tools/mailer.py auth` (the 7-day Testing quirk above).
- **"Signed in as X but the policy approves Y"** — you authorised a different Google account than the policy's sender; fix whichever is wrong.
- **"The policy is disabled"** — set `"enabled": true` in `my/email/policy.json` yourself; the agent is told not to flip it for you.
- **An email stuck `uncertain`** — `python3 tools/mailer.py verify`: it asks Gmail whether the message reached Sent, then either confirms it or frees it for `requeue`. For about 15 minutes after the attempt it refuses to conclude "not sent", because the Sent index lags and concluding early is how an email goes out twice. This is the designed answer to timeouts; nothing is ever blindly resent.
- **"rate limited"** — Google is throttling; try tomorrow. Do not raise limits to catch up.
- **A bounce** — the address is auto-suppressed; find the company's current address or use another channel.
- **`verify`/`bounces` refuse with "needs the read scope"** — you chose `send-only`; either re-auth with `--scopes standard`, or check the Sent folder and bounces by hand or through the connector.

## Privacy

Everything stays in `my/email/` on your machine: policy, contacts, suppressions, the outbox (your outgoing texts), the audit log. Incoming mail is read on demand and not stored. Tokens and the OAuth client are owner-readable files, git-ignored by name as well as by folder. The audit log keeps recipients and subjects, not bodies. What the agent reads passes through Anthropic like the rest of your session ([privacy-and-safety.md](privacy-and-safety.md)); the mailer itself talks only to `googleapis.com`.

## Limitations, honestly

- Attachment support through the Gmail *connector* is undocumented; CV attachments therefore go through the mailer only.
- The mailer needs the one-time Google Cloud setup above; there is no way around it that keeps the token this narrow.
- With `send-only` scope, uncertainty resolution and bounce detection need the connector or your eyes.
- Replies arriving on a different address than the one written to are matched by nobody; the inbox playbook catches them as ordinary replies instead.
- The agent cannot verify an address beyond its published source: a careers inbox nobody reads looks identical to a live one until it bounces or stays silent.
