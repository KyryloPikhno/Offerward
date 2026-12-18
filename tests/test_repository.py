"""Tests that keep the instructions consistent: commands, generated files and references.

python3 -m unittest discover -s tests
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "dev"))

import build_commands  # noqa: E402

REPO_PATH = re.compile(r"`((?:playbooks|reference|templates|tools|docs|examples|tests|dev)/[A-Za-z0-9_./-]+)`")
RELATIVE_LINK = re.compile(r"\]\((?!https?:|mailto:|#)([^)#]+)(?:#[^)]*)?\)")
SKILL_NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
INSTRUCTION_FILES = {"CLAUDE.md"}


def tracked_markdown() -> list[Path]:
    """Markdown files that belong to the repository, leaving out the person's private folder."""
    files = []
    for path in ROOT.rglob("*.md"):
        relative = path.relative_to(ROOT)
        private = relative.parts[0] == "my" and relative.name != "README.md"
        if not private and ".git" not in relative.parts:
            files.append(path)
    return files


class TestCommands(unittest.TestCase):
    def test_generated_files_are_up_to_date(self) -> None:
        for path, content in build_commands.expected_files().items():
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertTrue(path.exists(), "missing: run python3 dev/build_commands.py")
                self.assertEqual(path.read_text(encoding="utf-8"), content, "stale: run python3 dev/build_commands.py")

    def test_no_leftovers_from_removed_commands(self) -> None:
        leftovers = build_commands.stale_files(build_commands.expected_files())
        self.assertEqual(leftovers, [], "run python3 dev/build_commands.py")

    def test_names_follow_the_agent_skills_format(self) -> None:
        names = [command.name for command in build_commands.COMMANDS]
        self.assertEqual(len(names), len(set(names)), "command names must be unique")
        for command in build_commands.COMMANDS:
            with self.subTest(command=command.name):
                self.assertRegex(command.name, SKILL_NAME)
                self.assertTrue(command.name.startswith(build_commands.PREFIX))
                self.assertLessEqual(len(command.name), 64)
                self.assertLessEqual(len(command.description), 1024)

    def test_every_command_is_listed_for_people_and_for_the_agent(self) -> None:
        for document in ("CLAUDE.md", "README.md"):
            text = (ROOT / document).read_text(encoding="utf-8")
            for command in build_commands.COMMANDS:
                with self.subTest(document=document, command=command.name):
                    self.assertIn(f"| `{command.name}` |", text)

    def test_commands_point_to_files_that_exist(self) -> None:
        for command in build_commands.COMMANDS:
            for reference in REPO_PATH.findall(command.body):
                with self.subTest(command=command.name, reference=reference):
                    self.assertTrue((ROOT / reference).exists())


class TestReferences(unittest.TestCase):
    def test_every_path_mentioned_in_the_docs_exists(self) -> None:
        for path in tracked_markdown():
            text = path.read_text(encoding="utf-8")
            for reference in REPO_PATH.findall(text):
                with self.subTest(file=str(path.relative_to(ROOT)), reference=reference):
                    self.assertTrue((ROOT / reference).exists())
            for link in RELATIVE_LINK.findall(text):
                with self.subTest(file=str(path.relative_to(ROOT)), link=link):
                    self.assertTrue((path.parent / link).exists())

    def test_every_playbook_is_reachable_from_the_brief(self) -> None:
        brief = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
        for playbook in sorted((ROOT / "playbooks").glob("*.md")):
            with self.subTest(playbook=playbook.name):
                self.assertIn(playbook.name, brief)

    def test_the_brief_stays_small(self) -> None:
        # CLAUDE.md is loaded into every session: keep it a brief, not a book.
        self.assertLess((ROOT / "CLAUDE.md").stat().st_size, 32 * 1024)

    def test_instruction_files_exist_only_at_the_root(self) -> None:
        # Claude Code treats a nested CLAUDE.md as instructions for that folder, and
        # some file systems ignore case, so docs/claude.md would count too.
        for path in tracked_markdown():
            if path.parent != ROOT:
                with self.subTest(file=str(path.relative_to(ROOT))):
                    self.assertNotIn(path.name.upper(), {name.upper() for name in INSTRUCTION_FILES})


class TestEmailProtection(unittest.TestCase):
    """The email feature's technical guarantees: secrets stay out of git, sending is never pre-approved."""

    def settings(self) -> dict:
        return json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))

    def git_ignores(self, path: str) -> bool:
        result = subprocess.run(["git", "check-ignore", "-q", path], cwd=ROOT, capture_output=True)
        return result.returncode == 0

    def test_tokens_policy_and_outbox_are_never_tracked(self) -> None:
        private = (
            "my/email/policy.json",
            "my/email/credentials.json",
            "my/email/token.json",
            "my/email/contacts.csv",
            "my/email/log.csv",
            "my/email/outbox/e-20260101-abc123.json",
            "credentials.json",
            "client_secret_12345.json",
            "token.json",
        )
        for path in private:
            with self.subTest(path=path):
                self.assertTrue(self.git_ignores(path), f"{path} must be git-ignored")
        self.assertFalse(self.git_ignores("tools/mailer.py"))
        self.assertFalse(self.git_ignores("tests/test_mailer.py"))

    def test_sending_and_signing_in_are_never_pre_approved(self) -> None:
        # `policy attach` records the person's approval of a file, so it must prompt too.
        allow = self.settings()["permissions"]["allow"]
        for sensitive in ("send", "approve", "auth", "requeue", "policy attach", "policy:"):
            for entry in allow:
                with self.subTest(entry=entry, sensitive=sensitive):
                    self.assertNotIn(f"mailer.py {sensitive}", entry)

    def test_the_harmless_mailer_commands_are_pre_approved(self) -> None:
        allow = self.settings()["permissions"]["allow"]
        for harmless in ("status", "policy", "contacts", "queue", "followup", "search", "log"):
            with self.subTest(command=harmless):
                self.assertTrue(any(f"mailer.py {harmless}" in entry for entry in allow))

    def test_hand_edits_of_the_email_workspace_always_prompt(self) -> None:
        # The policy carries the person's approvals and log.csv is the audit trail, so a direct
        # file edit must never ride the broad Edit(/my/**) allow. Ask rules are evaluated before
        # allow rules whatever their specificity, and Edit rules also govern the Write tool.
        self.assertIn("Edit(/my/email/**)", self.settings()["permissions"].get("ask", []))


class TestGitProtection(unittest.TestCase):
    """The owner commits by hand: settings deny the git write commands and a hook catches wrapped forms."""

    HOOK = ROOT / ".claude" / "hooks" / "block-git-writes.sh"

    def run_hook(self, command: str) -> int:
        payload = json.dumps({"tool_input": {"command": command}})
        return subprocess.run([str(self.HOOK)], input=payload, capture_output=True, text=True).returncode

    def test_settings_deny_every_git_write_command(self) -> None:
        settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
        deny = settings["permissions"]["deny"]
        verbs = (
            "add", "commit", "push", "tag", "stash", "reset",
            "rebase", "merge", "cherry-pick", "pull", "config", "remote",
        )  # fmt: skip
        for verb in verbs:
            with self.subTest(verb=verb):
                self.assertIn(f"Bash(git {verb})", deny)
                self.assertIn(f"Bash(git {verb}:*)", deny)
        self.assertIn("Bash(gh)", deny)
        self.assertIn("Bash(gh:*)", deny)

    @unittest.skipUnless(os.name == "posix", "the hook is a POSIX shell script")
    def test_hook_blocks_git_writes_including_wrapped_forms(self) -> None:
        self.assertTrue(os.access(self.HOOK, os.X_OK), "the hook must be executable")
        blocked = (
            "git add .",
            'bash -c "git commit -m x"',
            "git -C /tmp push",
            "git -c user.name=x tag v1",
            "cd x && git stash",
            "git pull",
            "gh pr create",
            'bash -c "gh release create"',
        )
        for command in blocked:
            with self.subTest(command=command):
                self.assertEqual(self.run_hook(command), 2)

    @unittest.skipUnless(os.name == "posix", "the hook is a POSIX shell script")
    def test_hook_allows_read_only_git_and_everything_else(self) -> None:
        allowed = (
            "git status",
            "git log --oneline",
            "git diff",
            "git check-ignore my/cv.pdf",
            "python3 tools/metrics.py --brief",
            "grep gh README.md",
        )
        for command in allowed:
            with self.subTest(command=command):
                self.assertEqual(self.run_hook(command), 0)


if __name__ == "__main__":
    unittest.main()
