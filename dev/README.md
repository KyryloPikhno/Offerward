# Changing your copy

Offerward takes no outside changes, but your own copy is yours to adapt. This page says how the files fit together.

## Layout

| Path | Holds | Written for |
|---|---|---|
| `CLAUDE.md` | The agent's standing brief: rules, stages, routing, git limits | The agent |
| `playbooks/` | One step-by-step guide per stage | The agent |
| `reference/` | The CV and LinkedIn standards, review style, scoring, red flags, benchmarks, platforms, situations, add-ons | The agent, and curious people |
| `templates/` | Files the agent copies into `my/` and fills | The person |
| `tools/` | Tracker, metrics, scanner, CV builder | Both |
| `docs/` | Setup, automation, privacy, the rules with their reasons | People |
| `dev/` | The list of commands and the script that writes them out as Claude Code skills | You |

Keep `CLAUDE.md` short: detail belongs in a playbook or a reference file, read when needed. Do not add a file named `CLAUDE.md` below the root: Claude Code reads one as instructions for that folder.

## Commands

Commands are defined once, in `dev/build_commands.py`. The skills in `.claude/skills/` are generated from it: edit the list, then run

```bash
python3 dev/build_commands.py
```

A new or renamed command also goes into the tables in `CLAUDE.md` and `README.md`. The tests check all of this.

## Writing for the agent

- Say what to do, in order, in plain sentences. Give the reason when a rule could be misapplied without it.
- A number needs a source and a date. Without one, write it as advice, never as a fact.
- Nothing country-specific stated as universal. Where practice differs, tell the agent to look up the current local rule.
- Playbooks stay in English, without idioms that translate badly: the agent speaks the person's language.
- Examples use invented people and `example.com` addresses, never real data.

## Limits

No bulk auto-applying, no CAPTCHA bypass, no scraping behind a login, nothing invented and nothing hidden from screening software. No dependencies: the tools use the Python standard library only, so cloning is the whole installation.

## Checks

```bash
python3 -m unittest discover -s tests
```

```bash
ruff format && ruff check
```

Tests never touch the network. `.gitignore` tracks only the top-level files and folders it lists: add a `!` line for a new one.
