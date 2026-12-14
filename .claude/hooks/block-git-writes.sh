#!/bin/sh
# PreToolUse hook: block git and gh write commands anywhere in a Bash call.
# The owner of this repository commits, pushes and publishes by hand; the agent
# never does (see CLAUDE.md, "Git: the owner commits, never you"). The deny list
# in .claude/settings.json catches the plain forms; this hook also catches
# wrapped ones such as `bash -c "git add ."` or `git -C path commit`.
# A blocked command is the rule working, not an error to route around.
payload=$(cat)

interpreter=""
for candidate in python3 python py; do
  if command -v "$candidate" >/dev/null 2>&1; then
    interpreter="$candidate"
    break
  fi
done

if [ -z "$interpreter" ]; then
  # No Python to parse the call: fail closed on anything git- or gh-shaped.
  if printf '%s' "$payload" | grep -qE '(^|[^[:alnum:]_./-])(git|gh)([^[:alnum:]_-]|$)'; then
    echo "git and gh cannot be checked without Python, so they are blocked: the owner runs git by hand (CLAUDE.md)." >&2
    exit 2
  fi
  exit 0
fi

printf '%s' "$payload" | "$interpreter" -I -c '
import json, re, sys

GIT_WRITE = {
    "add", "commit", "push", "tag", "stash", "reset", "rebase", "merge",
    "cherry-pick", "pull", "config", "remote",
}
GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env", "--exec-path"}
WRAPPERS = {"sudo", "command", "builtin", "env", "time", "timeout", "nice", "nohup", "stdbuf", "xargs", "bash", "sh", "zsh", "dash"}

try:
    command = (json.load(sys.stdin).get("tool_input") or {}).get("command", "")
except Exception:
    sys.exit(0)

tokens = re.findall(r"[^\s;&|()`\"\x27<>]+", command)

# git: a write subcommand is blocked wherever the call appears in the text.
for i, token in enumerate(tokens):
    if token.rsplit("/", 1)[-1] != "git":
        continue
    rest = iter(tokens[i + 1 :])
    for arg in rest:
        if arg.split("=", 1)[0] in GIT_OPTIONS_WITH_VALUE:
            if "=" not in arg:
                next(rest, None)
            continue
        if arg.startswith("-"):
            continue
        if arg in GIT_WRITE:
            sys.stderr.write(f"git {arg} is blocked here: the owner stages, commits and pushes by hand (CLAUDE.md).\n")
            sys.exit(2)
        break

# gh: blocked only in command position, so prose mentioning "gh" passes.
for segment in re.split(r"[;&|\n]+|\$\(|[()`]", command):
    for word in segment.split():
        word = word.strip("\"\x27")
        name = word.rsplit("/", 1)[-1]
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", word) or name in WRAPPERS or word.startswith("-"):
            continue
        if name == "gh":
            sys.stderr.write("The GitHub CLI is blocked here: the owner performs every remote operation by hand (CLAUDE.md).\n")
            sys.exit(2)
        break
sys.exit(0)
'
