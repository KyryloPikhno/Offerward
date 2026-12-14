# Running it in Claude Code

The instructions live in `CLAUDE.md` at the repository root, with the playbooks beside it; Claude Code reads that file at the start of every session in this folder. This page covers the first run and how to give the agent hands: a browser, mail and a calendar.

Claude Code products change quickly. If a detail here no longer matches your version, the test is simple: open the folder, type `start`, and check that the agent greets you as Offerward and asks for a language. If it does not, tell it: "Read CLAUDE.md and follow it."

## The first run

1. Open the repository folder in Claude Code: the terminal (`claude`), the desktop app, the web app or the IDE extension.
2. Accept the trust prompt the first time. Until you do, Claude Code ignores the pre-approved permissions in `.claude/settings.json` and stops to ask for every command.
3. Type `start`.

## Commands

Every command is a Claude Code skill in `.claude/skills/`: type `/job-cv`, or just say what you need in your own words. The full list is in the [README](../README.md#commands). Typing `job-help` shows it in your language.

## Giving it a browser

This is the one connection worth five minutes before you start. With a browser the agent reads your LinkedIn profile and settings itself, searches job boards while logged in as you, sees "already applied" marks and fills forms. Without one it prepares everything and you copy, paste and click.

The agent drives **your own Chrome**, where you are already signed in. It never sees your passwords.

### Claude in Chrome

1. Install the [Claude in Chrome](https://chromewebstore.google.com/detail/claude/fcoeoabgfenejglbffodgkkbkcdhcgfn) extension and sign it in to the same Claude account.
2. Start Claude Code with the browser on:

   ```bash
   claude --chrome
   ```

   Already in a session? Type `/exit` and start again with the command above.
3. To have it on every time, type `/chrome` and choose to enable it by default.

It needs a Claude plan (Pro, Max, Team or Enterprise) and sign-in with `/login`, not an API key. The extension must be signed in to the same Claude account as Claude Code: `/status` shows the organization on both sides. When the agent first opens a site, Chrome asks whether to allow it.

To check it works, type `/chrome`: it shows the extension as connected. Then ask the agent to open a page and tell you its title. If the browser tools stop answering in the middle of a session, the extension has gone idle: type `/chrome` and reconnect it. The connection also drops when Claude Code updates itself while Chrome stays open: quit Chrome fully and reopen it, and the extension reconnects on its own. If the extension is enabled in more than one Chrome profile, every profile connects and the agent asks which one to use before its first browser action; enabling it only in the profile you job-hunt with avoids the question.

The repository's `.claude/settings.json` pre-approves the safe steps of a review (reading pages, the tools in `tools/`, `pdftotext`, `pdfinfo`, `pdffonts` and `pdftohtml -stdout`, read-only checks of installed add-ons, edits inside `my/`), so Claude Code does not stop to ask in the middle of one. Claude Code applies that list only after you have opened the folder once and accepted its trust prompt; in a folder never opened that way it ignores the list. See [privacy-and-safety.md](privacy-and-safety.md).

### Claude desktop app

The Code tab has a browser of its own next to the chat. Sign in to LinkedIn there once, or import the sign-in from your own browser through the pane's menu, choosing only linkedin.com. Claude in Chrome works in the app too, if you would rather it used your Chrome.

### Browser MCP servers

If you cannot use Claude in Chrome, add a browser MCP server instead:

```bash
claude mcp add playwright npx @playwright/mcp@latest
```

Connect [Playwright MCP](https://github.com/microsoft/playwright-mcp) to your running Chrome (its browser extension mode) rather than letting it open a fresh browser, which has none of your sign-ins; its README has the current steps. Use version 0.0.78 or newer and keep `@latest` in the command rather than pinning an old one: up to 0.0.68 every page load and click put the whole page into the agent's context, and `browser_find` arrived in 0.0.78. On a large page a full snapshot can cost tens of thousands of tokens and a search a few hundred ([measured here](https://garyparker.dev/blog/playwright-mcp-vs-cli-tokens)). [Chrome DevTools MCP](https://github.com/ChromeDevTools/chrome-devtools-mcp) works as well, as a Claude Code plugin; `reference/skills.md` has the install commands.

Either way the agent gets everything in that Chrome profile, so use the profile you job-hunt with.

Whatever you use:

- You sign in to every site yourself.
- The agent works in one tab at a time, at reading speed.
- If a site shows a verification step or a warning, the agent stops and tells you.

Avoid tools that ask for your LinkedIn password or session cookie, and tools that call a job site's private interfaces. Both put your account at risk.

## Giving it mail and a calendar

With mail access the agent finds confirmations, rejections and recruiter messages, and drafts replies. With a calendar it books interviews with a preparation slot.

**Gmail and Google Calendar** connect through Claude's connectors, not through `claude mcp add` (they do not support local OAuth from Claude Code). Turn them on in your claude.ai settings under Connectors, sign in with your Google account there, then start a new Claude Code session: `/mcp` lists them. They ride on the same claude.ai sign-in as the browser, so an API key alone does not bring them in.

The connectors are not read-only: the tools can send and change things. The agent's own rules still hold — it asks before sending anything, and no message goes out without your approval of the exact text. If you want a mailbox the agent cannot write to at all, use an MCP server for your provider that offers a read-only mode, and read the permissions on the Google consent screen before approving them.

Other mail and calendar providers connect through an MCP server of their own. Read access is enough to start; the agent drafts and you send.

For the email outreach channel — the agent sending applications and inquiries from your Gmail under limits you set, with your CV attached — see [email.md](email.md) or type `job-email-setup`. It uses its own narrow sign-in (read and send only, nothing else possible) and stays switched off until you enable it.

To check mail works, ask the agent to find messages about interviews and say only how many there are. To check the calendar, ask what is on it next week.

Without mail access, forward or paste what arrives.

## Python

The tools need Python 3.9 or newer and nothing else.

```bash
python3 --version
```

On Windows the command is usually `python` or `py`. If Python is missing, the agent keeps the tracker by hand in the same format, and the reports are unavailable until Python is installed.

On macOS, a Python installed from python.org may lack root certificates, which breaks `tools/scan.py` with a certificate error. The scanner falls back to `curl` automatically. To fix it properly, run the "Install Certificates" command in the Python folder under Applications.

## Starting, resuming, switching

- **Start:** type `start`.
- **Resume:** type `continue`, or just say what you need. The agent reads `my/state.md` and picks up.
- **One task:** say it: "review my CV", "prepare me for an interview at Acme on Friday".
- **Switching machines or sessions:** the state is in files, so you can stop in one session and continue in another. The new one reads `my/state.md` first.
- **Changing the language or the autonomy level:** tell it. It updates `my/state.md` and `my/profile.md`.

## Updating

```bash
git pull
```

Your data in `my/` is untouched by updates.
