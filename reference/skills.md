# Add-ons: a seed list

Skills, plugins and servers from other projects that can work alongside Offerward, for `playbooks/15-skills.md`. Checked on 2026-11-26 against GitHub (stars, license, last update). They age: before recommending one, check that it is still maintained, what its license allows and what it would install.

Offerward stays in charge. Its rules in `CLAUDE.md` apply to everything an add-on does, and where an add-on's instructions disagree (asking for numbers, applying in bulk, sending messages by itself, scraping, asking for a password), the rule wins and you tell the person. One source of truth stays: the facts in `my/cv/master.md` and the tracker in `my/tracker/`.

## Recommended when they fit

| Add-on | What it adds | Serves | Install | Needs |
|---|---|---|---|---|
| **Claude in Chrome** (Anthropic) | Claude Code works in their own signed-in Chrome | Every step that reads LinkedIn, boards and forms | `docs/setup.md`, "Giving it a browser" | Chrome, a Claude plan |
| **Chrome DevTools MCP** (ChromeDevTools/chrome-devtools-mcp, 59k stars, Apache-2.0) | Another way to drive their own Chrome, over its debugging port | The same | `/plugin marketplace add ChromeDevTools/chrome-devtools-mcp`, then `/plugin install chrome-devtools-mcp@chrome-devtools-plugins` | Chrome 144 or newer, Node.js |
| **Playwright MCP** (microsoft/playwright-mcp, 40k stars, Apache-2.0) | Another browser server | The same | `claude mcp add playwright npx @playwright/mcp@latest`; add `--extension` and its Chrome extension to work in their own Chrome | Node.js. Without `--extension` it opens a fresh browser with none of their sign-ins. 0.0.78 or newer (has `browser_find`); search with it before taking a full snapshot |
| **Document skills** (anthropics/skills, 201k stars, Apache-2.0) | Word, PDF, Excel and PowerPoint files: a .docx CV when a form insists on Word, filling a PDF form, the tracker as a spreadsheet | 01 export, 07 apply, 12 review | `/plugin marketplace add anthropics/skills`, then `/plugin install document-skills@anthropic-agent-skills` | Nothing beyond Claude Code |

## Useful for some people

| Add-on | What it adds | How it works with Offerward | Install | Watch for |
|---|---|---|---|---|
| **career-ops** (career-ops-hq/career-ops, 85k stars, MIT) | A deep 1 to 5 evaluation of a vacancy against the CV, board scanning, a tailored resume and cover letter as PDF, interview preparation, its own tracker. The person presses Submit | A second opinion on a 4 or a 5, or a batch of links scored at once. Its verdict goes into the tracker note; the Offerward score and rules decide | `/plugin marketplace add career-ops-hq/career-ops`, then `/plugin install career-ops@career-ops`, used as `/career-ops:career-ops` | Node.js; Playwright for PDFs. Keeps its own copy of the CV and its own tracker in `~/career-ops-data`: a copy outside `my/`, made only with their yes |
| **ai-job-search** (ai-job-search-dev/ai-job-search, 74k stars, MIT) | A framework for Claude Code: posting evaluation, CVs and cover letters in LaTeX, interview preparation, community "portal" skills for job boards | For a typeset LaTeX CV, or a board it has a portal for. It runs in its own fork; bring the facts over from `my/cv/master.md` | Fork it on GitHub and clone the fork into its own folder | LaTeX. Read a portal's code before copying it in, as its README says. Leave out its `linkedin-search` portal: LinkedIn's user agreement forbids scripts that scrape it |
| **ResumeSkills** (Paramchoudhary/ResumeSkills, 3.4k stars, MIT) | Twenty small skills: cover letters, interview preparation, salary negotiation, offer comparison, CVs for academic, executive, creative and technical roles, a career-changer translator | Extra depth inside an Offerward step: `academic-cv-builder` or `career-changer-translator` in 01, `cover-letter-generator` in 07, `salary-negotiation-prep` and `offer-comparison-analyzer` in 11 | `npx skills add Paramchoudhary/ResumeSkills -g -y` installs all; copying single folders from its `skills/` directory installs only those | Leave out `resume-quantifier`, and any advice to add metrics: Offerward never asks for numbers. None of them may change a fact. Last updated in June 2026 |
| **Resume-Matcher** (srbhr/Resume-Matcher, 29k stars, Apache-2.0) | A local web app: a master resume tailored per vacancy in a visual editor, PDF export, cover letters, many model providers | For people who would rather edit their CV on screen than in Markdown. Start it from the text of `my/cv/master.md` | One Docker container, or `git clone` with `uv` and `npm` | A terminal setup. Its own README warns that its "Claude subscription" mode may count as a third-party app using a Claude plan; use an API key or a local model instead |

## Not recommended

| Tool | Why |
|---|---|
| **AIHawk**, Jobs_Applier_AI_Agent (feder-cr, 33k stars, MIT) | Applies on LinkedIn in bulk while they sleep. It breaks rule 10 and LinkedIn's terms, accounts get restricted, and weak applications go out under their name |
| **JobSpy** (speedyapply/JobSpy, 4.8k stars, MIT) | Scrapes LinkedIn, Indeed, Glassdoor and other boards against their terms. Offerward reads public feeds (`tools/scan.py`) and their own browser instead |
| **proficiently-claude-skills** (proficientlyjobs, 474 stars) | No license, so it may not be copied or adapted; last updated in March 2026 |

## Finding newer ones

Search GitHub for terms such as "job search agent", "resume skills", "claude code job search", sorted by stars, and read before suggesting: the last commit, the license, what it installs and runs, where it sends data, and whether its instructions agree with Offerward's rules.
