"""Tests for the email tool. Standard library only; every network call is faked.

python3 -m unittest discover -s tests
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import socket
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import mailer  # noqa: E402
import tracker  # noqa: E402

TODAY = "2026-01-10"
PDF_BYTES = b"%PDF-1.4 fake-but-harmless"


class FakeGoogle:
    """Answers mailer's HTTP calls the way the tests direct, and remembers them."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []
        self.send_response: tuple[int, dict] | Exception = (200, {"id": "g-1", "threadId": "t-1"})
        self.searches: dict[str, list[dict]] = {}  # substring of the query -> message list
        self.messages: dict[str, dict[str, str]] = {}  # gmail id -> its headers

    def __call__(self, url: str, data=None, headers=None, method: str = "GET"):
        self.calls.append((method, url))
        if url.endswith("messages/send"):
            if isinstance(self.send_response, Exception):
                raise self.send_response
            status, body = self.send_response
            return status, json.dumps(body).encode()
        if "/messages?" in url:
            from urllib.parse import parse_qs, urlsplit

            query = parse_qs(urlsplit(url).query).get("q", [""])[0]
            for needle, messages in self.searches.items():
                if needle in query:
                    return 200, json.dumps({"messages": messages}).encode()
            return 200, b"{}"
        if "/messages/" in url:
            from urllib.parse import urlsplit

            gmail_id = urlsplit(url).path.rsplit("/", 1)[-1]
            if gmail_id in self.messages:
                headers = [{"name": k, "value": v} for k, v in self.messages[gmail_id].items()]
                return 200, json.dumps({"payload": {"headers": headers}, "threadId": "t-x"}).encode()
        raise AssertionError(f"unexpected network call: {method} {url}")


class MailerCase(unittest.TestCase):
    """Runs mailer commands against temporary folders, a fixed today and a fake Google."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.email = base / "email"
        self.trk = base / "tracker"
        self.my = base / "my"
        self.my.mkdir()
        self.addCleanup(self._tmp.cleanup)
        for name in ("JOBSEARCH_TODAY", "JOBSEARCH_EMAIL", "JOBSEARCH_DATA", "JOBSEARCH_MY"):
            self.addCleanup(os.environ.pop, name, None)
        os.environ["JOBSEARCH_EMAIL"] = str(self.email)
        os.environ["JOBSEARCH_DATA"] = str(self.trk)
        os.environ["JOBSEARCH_MY"] = str(self.my)
        self.google = FakeGoogle()
        self._real_http = mailer._http
        mailer._http = self.google
        self.addCleanup(setattr, mailer, "_http", self._real_http)
        self.run_cli(TODAY, "init")
        self.tracker_cli(TODAY, "init")
        self.write_policy()
        self.write_token()

    def run_cli(self, day: str, *argv: str) -> tuple[int, str]:
        os.environ["JOBSEARCH_TODAY"] = day
        out = io.StringIO()
        code = 0
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                mailer.main(list(argv))
            except SystemExit as exit_:
                code = exit_.code if isinstance(exit_.code, int) else 1
                if isinstance(exit_.code, str):
                    out.write(exit_.code)
        return code, out.getvalue()

    def tracker_cli(self, day: str, *argv: str) -> tuple[int, str]:
        os.environ["JOBSEARCH_TODAY"] = day
        out = io.StringIO()
        code = 0
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                tracker.main(["--data", str(self.trk), *argv])
            except SystemExit as exit_:
                code = exit_.code if isinstance(exit_.code, int) else 1
        return code, out.getvalue()

    def write_policy(self, **overrides) -> None:
        policy = dict(mailer.DEFAULT_POLICY)
        policy.update(
            enabled=True,
            sender_name="Alex Rivera",
            sender_email="alex.rivera@example.com",
            approved_templates={
                "tpl-apply": {
                    "situation": "application to a posting that asks for email applications",
                    "approved_on": "2026-01-01",
                    "subject": "Application: {Role}",
                    "body": "Hello, I am applying for {Role}.",
                },
                "tpl-follow": {
                    "situation": "first follow-up after a week of silence",
                    "approved_on": "2026-01-01",
                    "subject": "Re: {Original subject}",
                    "body": "Still interested in {Role}.",
                },
            },
        )
        policy.update(overrides)
        mailer.write_json(self.email / "policy.json", policy)

    def write_token(self, scopes=("standard",), account="alex.rivera@example.com") -> None:
        names = mailer.SCOPE_SETS[scopes[0]] if scopes and scopes[0] in mailer.SCOPE_SETS else list(scopes)
        mailer.write_json(
            self.email / "token.json",
            {
                "refresh_token": "r",
                "access_token": "a",
                "expiry": "2099-01-01T00:00:00",
                "scopes": names,
                "account_email": account,
            },
            private=True,
        )

    def add_contact(self, email: str = "jobs@acme.example", company: str = "Acme", **extra) -> tuple[int, str]:
        argv = ["contacts", "add", "--email", email, "--company", company,
                "--source", extra.pop("source", "https://acme.example/careers")]  # fmt: skip
        for key, value in extra.items():
            argv += [f"--{key}", value]
        return self.run_cli(TODAY, *argv)

    def queue(self, day: str = TODAY, **overrides) -> tuple[int, str]:
        options = {
            "kind": "application",
            "to": "jobs@acme.example",
            "company": "Acme",
            "subject": "Application: Designer",
            "body": "Hello, I would like to apply.",
            "source": "https://acme.example/jobs/1",
        }
        options.update(overrides)
        argv = ["queue"]
        for key, value in options.items():
            if value is None:
                continue
            argv.append(f"--{key.replace('_', '-')}")
            if value != "":  # a flag such as --force takes no value
                argv.append(value)
        return self.run_cli(day, *argv)

    def age_attempt(self, op_id: str) -> None:
        """Make an unresolved attempt old enough for verify to trust an empty Sent search."""
        op = mailer.load_op(self.email, op_id)
        op["last_attempt"] = "2020-01-01T00:00:00"
        mailer.save_op(self.email, op)

    def queued_id(self, text: str) -> str:
        for word in text.split():
            if word.startswith("e-"):
                return word
        raise AssertionError(f"no operation id in: {text}")

    def ops(self) -> list[dict]:
        return mailer.list_ops(self.email)


class TestValidation(MailerCase):
    def test_addresses_are_checked(self) -> None:
        for bad in ("not-an-email", "a b@x.com", "a@@x.com", "a@x", "jobs@acme..example"):
            code, text = self.add_contact(email=bad)
            self.assertEqual(code, 1, bad)
            self.assertIn("not a valid email", text)

    def test_header_injection_is_refused(self) -> None:
        self.add_contact()
        code, text = self.queue(subject="Hi\r\nBcc: everyone@example.com")
        self.assertEqual(code, 3)
        self.assertIn("control character", text)
        code, text = self.add_contact(email="x@acme.example", name="Eve\nvil")
        self.assertEqual(code, 3)

    def test_punctuation_placeholders_are_also_caught(self) -> None:
        self.add_contact()
        code, text = self.queue(body="Hello{, Name if named}, I would like to apply.")
        self.assertEqual(code, 3)
        self.assertIn("unfilled placeholder", text)

    def test_unfilled_template_placeholder_is_refused(self) -> None:
        self.add_contact()
        code, text = self.queue(body="Dear {Name}, I apply.")
        self.assertEqual(code, 3)
        self.assertIn("placeholder", text)

    def test_contact_needs_the_page_it_was_published_on(self) -> None:
        code, text = self.run_cli(
            TODAY, "contacts", "add", "--email", "jobs@acme.example", "--company", "Acme", "--source", "guessed"
        )
        self.assertEqual(code, 1)
        self.assertIn("Never guess", text)

    def test_unknown_recipient_is_refused(self) -> None:
        code, text = self.queue()  # no contacts add first
        self.assertEqual(code, 3)
        self.assertIn("not in contacts", text)


class TestPolicy(MailerCase):
    def test_default_policy_is_disabled_and_conservative(self) -> None:
        self.assertFalse(mailer.DEFAULT_POLICY["enabled"])
        self.assertLessEqual(mailer.DEFAULT_POLICY["daily_send_limit"], 5)
        self.assertNotIn("personal", mailer.DEFAULT_POLICY["allowed_recipient_categories"])

    def test_policy_check_finds_problems(self) -> None:
        self.write_policy(sender_email="nonsense", daily_send_limit=100)
        code, text = self.run_cli(TODAY, "policy", "check")
        self.assertEqual(code, 1)
        self.assertIn("sender_email", text)
        self.assertIn("daily_send_limit", text)

    def test_disallowed_category_is_refused(self) -> None:
        self.add_contact(email="someone@acme.example", category="personal")
        code, text = self.queue(to="someone@acme.example")
        self.assertEqual(code, 3)
        self.assertIn("category", text)

    def test_unknown_template_is_refused(self) -> None:
        self.add_contact()
        code, text = self.queue(template="tpl-nonexistent")
        self.assertEqual(code, 3)
        self.assertIn("not an approved template", text)

    def test_scope_whitelist_covers_only_read_send_identity(self) -> None:
        for scopes in mailer.SCOPE_SETS.values():
            self.assertTrue(set(scopes) <= mailer.SCOPE_WHITELIST)
        for forbidden in ("gmail.modify", "gmail.settings", "mail.google.com", "gmail.compose"):
            self.assertFalse(any(forbidden in scope for scope in mailer.SCOPE_WHITELIST), forbidden)

    def test_credentials_file_both_shapes(self) -> None:
        mailer.write_json(self.email / "credentials.json", {"installed": {"client_id": "i", "client_secret": "s"}})
        self.assertEqual(mailer.load_credentials(self.email)["client_id"], "i")
        mailer.write_json(self.email / "credentials.json", {"client_id": "i2", "client_secret": "s2"})
        self.assertEqual(mailer.load_credentials(self.email)["client_id"], "i2")


class TestQueueDedup(MailerCase):
    def setUp(self) -> None:
        super().setUp()
        self.add_contact()

    def test_same_recipient_is_refused(self) -> None:
        code, _ = self.queue()
        self.assertEqual(code, 0)
        code, text = self.queue(subject="Another try")
        self.assertEqual(code, 3)
        self.assertIn("already written to", text)

    def test_company_cooldown_and_force(self) -> None:
        code, text = self.queue(template="tpl-apply", body="Hello, I am applying for Designer.")
        op_id = self.queued_id(text)
        self.run_cli(TODAY, "send", op_id)
        self.add_contact(email="hr@acme.example")
        code, text = self.queue(day="2026-01-12", to="hr@acme.example", subject="Question")
        self.assertEqual(code, 3)
        self.assertIn("cooldown", text)
        code, _ = self.queue(day="2026-01-12", to="hr@acme.example", subject="Question", force="")
        self.assertEqual(code, 0)

    def test_per_company_limit_cannot_be_forced(self) -> None:
        self.queue()
        self.add_contact(email="hr@acme.example")
        self.queue(day="2026-02-01", to="hr@acme.example", subject="Second person")
        self.add_contact(email="talent@acme.example")
        code, text = self.queue(day="2026-03-01", to="talent@acme.example", subject="Third", force="")
        self.assertEqual(code, 3)
        self.assertIn("per_company_limit", text)

    def test_shared_mail_hosts_do_not_merge_companies(self) -> None:
        self.add_contact(email="acme.hiring@gmail.com", company="Acme", category="posting")
        self.add_contact(email="beta.hiring@gmail.com", company="Beta", category="posting")
        self.queue(to="acme.hiring@gmail.com")
        code, _ = self.queue(to="beta.hiring@gmail.com", company="Beta")
        self.assertEqual(code, 0)

    def test_suppressed_recipient_is_refused_even_with_force(self) -> None:
        self.run_cli(TODAY, "suppress", "add", "jobs@acme.example", "--reason", "asked to stop")
        code, text = self.queue(force="")
        self.assertEqual(code, 3)
        self.assertIn("do-not-contact", text)

    def test_suppressed_domain_covers_every_address(self) -> None:
        self.run_cli(TODAY, "suppress", "add", "acme.example", "--reason", "company asked")
        self.add_contact(email="hr@acme.example")
        code, text = self.queue(to="hr@acme.example")
        self.assertEqual(code, 3)

    def add_application(self) -> None:
        self.tracker_cli(TODAY, "add", "--company", "Acme", "--role", "Designer",
                         "--url", "https://acme.example/jobs/1", "--source", "test")  # fmt: skip

    def test_closed_application_gets_nothing_more(self) -> None:
        self.add_application()
        self.tracker_cli(TODAY, "close", "A001", "rejected")
        code, text = self.queue(app="A001")
        self.assertEqual(code, 3)
        self.assertIn("closed", text)


class TestSending(MailerCase):
    def setUp(self) -> None:
        super().setUp()
        self.add_contact()

    def approved_op(self, **overrides) -> str:
        code, text = self.queue(**overrides)
        self.assertEqual(code, 0, text)
        op_id = self.queued_id(text)
        code, _ = self.run_cli(TODAY, "approve", op_id)
        self.assertEqual(code, 0)
        return op_id

    def test_send_needs_approval(self) -> None:
        code, text = self.queue()
        op_id = self.queued_id(text)
        code, text = self.run_cli(TODAY, "send", op_id)
        self.assertIn("no approval", text)
        self.assertEqual(self.ops()[0]["state"], "queued")

    def test_send_needs_the_policy_enabled(self) -> None:
        self.write_policy(enabled=False)
        op_id = self.approved_op()
        _, text = self.run_cli(TODAY, "send", op_id)
        self.assertIn("disabled", text)
        self.assertEqual(self.ops()[0]["state"], "queued")

    def test_happy_path_updates_everything(self) -> None:
        self.tracker_cli(TODAY, "add", "--company", "Acme", "--role", "Designer",
                         "--url", "https://acme.example/jobs/1", "--source", "test")  # fmt: skip
        op_id = self.approved_op(app="A001")
        code, text = self.run_cli(TODAY, "send", op_id)
        self.assertEqual(code, 0)
        self.assertIn("Sent", text)
        op = self.ops()[0]
        self.assertEqual((op["state"], op["gmail_id"]), ("sent", "g-1"))
        outreach = tracker.read_csv(self.trk / "outreach.csv", tracker.OUTREACH_FIELDS)
        self.assertEqual(len(outreach), 1)
        self.assertEqual(outreach[0]["platform"], "email")
        contacts = mailer.load_contacts(self.email)
        self.assertEqual(contacts[0]["status"], "contacted")
        self.assertEqual(contacts[0]["last_contacted"], TODAY)
        log = mailer.read_log(self.email)
        self.assertEqual(log[-1]["result"], "sent")
        self.assertNotIn("Hello", json.dumps(log))  # the audit log never holds the body

    def test_sending_twice_is_refused(self) -> None:
        op_id = self.approved_op()
        self.run_cli(TODAY, "send", op_id)
        sends = len([c for c in self.google.calls if c[1].endswith("messages/send")])
        _, text = self.run_cli(TODAY, "send", op_id)
        self.assertIn("already sent", text)
        self.assertEqual(len([c for c in self.google.calls if c[1].endswith("messages/send")]), sends)

    def test_daily_limit_is_enforced(self) -> None:
        self.write_policy(daily_send_limit=1)
        first = self.approved_op(template=None)
        self.add_contact(email="jobs@beta.example", company="Beta")
        second = self.approved_op(to="jobs@beta.example", company="Beta", subject="Application: Beta")
        self.run_cli(TODAY, "send", first)
        _, text = self.run_cli(TODAY, "send", second)
        self.assertIn("limit", text)
        states = sorted(op["state"] for op in self.ops())
        self.assertEqual(states, ["queued", "sent"])

    def test_template_send_needs_no_separate_approval(self) -> None:
        code, text = self.queue(template="tpl-apply", body="Hello, I am applying for Designer.")
        op_id = self.queued_id(text)
        code, text = self.run_cli(TODAY, "send", op_id)
        self.assertEqual(self.ops()[0]["state"], "sent")

    def test_text_that_is_not_the_approved_wording_cannot_ride_a_template(self) -> None:
        code, text = self.queue(template="tpl-apply", body="Completely different text the person never saw.")
        self.assertEqual(code, 3)
        self.assertIn("not the approved wording", text)
        code, text = self.queue(template="tpl-apply", body="Hello, I am applying for Designer.",
                                subject="You won a prize")  # fmt: skip
        self.assertEqual(code, 3)
        self.assertIn("not the approved wording", text)

    def test_wrong_signed_in_account_is_refused(self) -> None:
        self.write_token(account="someone.else@example.com")
        op_id = self.approved_op()
        _, text = self.run_cli(TODAY, "send", op_id)
        self.assertIn("signed in as someone.else@example.com", text)
        self.assertEqual(self.ops()[0]["state"], "queued")

    def test_timeout_leaves_the_send_uncertain_and_blocks_retry(self) -> None:
        op_id = self.approved_op()
        self.google.send_response = socket.timeout("no answer")
        self.run_cli(TODAY, "send", op_id)
        self.assertEqual(self.ops()[0]["state"], "uncertain")
        self.google.send_response = (200, {"id": "g-2"})
        _, text = self.run_cli(TODAY, "send", op_id)
        self.assertIn("verify", text)
        self.assertEqual(self.ops()[0]["state"], "uncertain")

    def test_verify_confirms_or_releases(self) -> None:
        op_id = self.approved_op()
        self.google.send_response = socket.timeout("no answer")
        self.run_cli(TODAY, "send", op_id)
        self.assertEqual(mailer.sent_today(self.email), 1)  # an uncertain send counts against the limit
        self.google.searches["rfc822msgid"] = [{"id": "g-9"}]
        self.run_cli(TODAY, "verify", op_id)
        op = self.ops()[0]
        self.assertEqual((op["state"], op["gmail_id"]), ("sent", "g-9"))

    def test_verify_waits_before_trusting_an_empty_search(self) -> None:
        op_id = self.approved_op()
        self.google.send_response = socket.timeout("no answer")
        self.run_cli(TODAY, "send", op_id)
        self.google.searches["rfc822msgid"] = []
        _, text = self.run_cli(TODAY, "verify", op_id)  # seconds after the attempt: too early to conclude
        self.assertIn("still uncertain", text)
        self.assertEqual(self.ops()[0]["state"], "uncertain")

    def test_verify_not_found_frees_the_slot_and_requeue_makes_a_new_id(self) -> None:
        op_id = self.approved_op()
        self.google.send_response = socket.timeout("no answer")
        self.run_cli(TODAY, "send", op_id)
        self.google.searches["rfc822msgid"] = []
        self.age_attempt(op_id)
        self.run_cli(TODAY, "verify", op_id)
        old = mailer.load_op(self.email, op_id)
        self.assertEqual(old["state"], "failed")
        self.assertEqual(mailer.sent_today(self.email), 0)
        code, text = self.run_cli(TODAY, "requeue", op_id)
        self.assertEqual(code, 0)
        new = [op for op in self.ops() if op["state"] == "queued"]
        self.assertEqual(len(new), 1)
        self.assertNotEqual(new[0]["op_id"], op_id)
        self.assertNotEqual(new[0]["message_id"], old["message_id"])

    def test_verify_finds_the_email_even_when_gmail_dropped_our_message_id(self) -> None:
        # Gmail offers no idempotency key; if it did not keep or index our Message-ID, the
        # recipient-and-subject fallback must still find the email rather than invite a resend.
        op_id = self.approved_op()
        self.google.send_response = socket.timeout("no answer")
        self.run_cli(TODAY, "send", op_id)
        self.age_attempt(op_id)
        self.google.searches["rfc822msgid"] = []
        self.google.searches["in:sent to:jobs@acme.example"] = [{"id": "g-7"}]
        self.google.messages["g-7"] = {"Subject": "Application: Designer"}
        self.run_cli(TODAY, "verify", op_id)
        op = self.ops()[0]
        self.assertEqual((op["state"], op["gmail_id"]), ("sent", "g-7"))

    def test_verify_does_not_mistake_a_different_email_for_ours(self) -> None:
        op_id = self.approved_op()
        self.google.send_response = socket.timeout("no answer")
        self.run_cli(TODAY, "send", op_id)
        self.age_attempt(op_id)
        self.google.searches["rfc822msgid"] = []
        self.google.searches["in:sent to:jobs@acme.example"] = [{"id": "g-8"}]
        self.google.messages["g-8"] = {"Subject": "Re: an old unrelated thread"}
        _, text = self.run_cli(TODAY, "verify", op_id)
        self.assertIn("Not sent", text)
        self.assertEqual(self.ops()[0]["state"], "failed")

    def test_verify_never_borrows_another_message_for_a_reply(self) -> None:
        # Replies share the thread's "Re:" subject, so only the Message-ID can prove one of them.
        code, text = self.queue(kind="reply", subject="Re: Application: Designer", body="Thanks; see attached.")
        op_id = self.queued_id(text)
        self.run_cli(TODAY, "approve", op_id)
        self.google.send_response = socket.timeout("no answer")
        self.run_cli(TODAY, "send", op_id)
        self.age_attempt(op_id)
        self.google.searches["rfc822msgid"] = []
        self.google.searches["in:sent to:jobs@acme.example"] = [{"id": "g-5"}]
        self.google.messages["g-5"] = {"Subject": "Re: Application: Designer"}
        self.run_cli(TODAY, "verify", op_id)
        self.assertEqual(mailer.load_op(self.email, op_id)["state"], "failed")

    def test_windows_never_probes_a_lock_with_a_kill_signal(self) -> None:
        # os.kill(pid, 0) on Windows terminates the target, so there the holder is never probed:
        # even a dead holder's lock stands until the person removes the file themselves.
        op_id = self.approved_op()
        self.addCleanup(setattr, mailer.Lock, "probe_with_kill", mailer.Lock.probe_with_kill)
        mailer.Lock.probe_with_kill = False
        mailer.write_json(self.email / ".lock", {"pid": 99999999, "started": mailer.now_stamp()})
        code, text = self.run_cli(TODAY, "send", op_id)
        self.assertEqual(code, 1)
        self.assertIn("Another send is running", text)
        self.assertEqual(self.ops()[0]["state"], "queued")

    def test_requeue_reruns_the_queue_gate(self) -> None:
        code, text = self.queue()
        first = self.queued_id(text)
        self.run_cli(TODAY, "cancel", first)
        second = self.approved_op()  # same recipient; allowed only because the first is canceled
        self.run_cli(TODAY, "send", second)
        code, text = self.run_cli(TODAY, "requeue", first)
        self.assertEqual(code, 1)
        self.assertIn("one thread per person", text)
        self.assertEqual(sorted(op["state"] for op in self.ops()), ["canceled", "sent"])

    def test_a_canceled_email_comes_back_unapproved(self) -> None:
        op_id = self.approved_op()
        self.run_cli(TODAY, "cancel", op_id)
        code, text = self.run_cli(TODAY, "requeue", op_id)
        self.assertEqual(code, 0, text)
        self.assertIn("fresh approval", text)
        requeued = [op for op in self.ops() if op["state"] == "queued"]
        self.assertEqual(requeued[0]["approved"], "")

    def test_the_tracker_mirror_is_idempotent(self) -> None:
        self.tracker_cli(TODAY, "add", "--company", "Acme", "--role", "Designer",
                         "--url", "https://acme.example/jobs/1", "--source", "test")  # fmt: skip
        op_id = self.approved_op(app="A001")
        self.run_cli(TODAY, "send", op_id)
        note = mailer.record_in_tracker(mailer.load_op(self.email, op_id))
        self.assertEqual(note, "already in the tracker")
        outreach = tracker.read_csv(self.trk / "outreach.csv", tracker.OUTREACH_FIELDS)
        self.assertEqual(len(outreach), 1)

    def test_connection_refused_fails_safely(self) -> None:
        op_id = self.approved_op()
        self.google.send_response = ConnectionRefusedError("down")

        def refuse_connection(url, **kwargs):
            if url.endswith("messages/send"):
                import urllib.error

                raise urllib.error.URLError(ConnectionRefusedError("down"))
            return FakeGoogle.__call__(self.google, url, **kwargs)

        mailer._http = refuse_connection
        self.run_cli(TODAY, "send", op_id)
        self.assertEqual(self.ops()[0]["state"], "failed")
        self.assertIn("never reached", self.ops()[0]["error"])

    def test_rate_limit_fails_without_uncertainty(self) -> None:
        op_id = self.approved_op()
        self.google.send_response = (429, {"error": {"message": "rate limit exceeded"}})
        self.run_cli(TODAY, "send", op_id)
        op = self.ops()[0]
        self.assertEqual(op["state"], "failed")
        self.assertIn("rate limited", op["error"])

    def test_expired_auth_fails_with_the_reauth_hint(self) -> None:
        op_id = self.approved_op()
        self.google.send_response = (401, {"error": {"message": "invalid credentials"}})
        self.run_cli(TODAY, "send", op_id)
        self.assertIn("auth", self.ops()[0]["error"])

    def test_interrupted_send_is_never_resent_blindly(self) -> None:
        op_id = self.approved_op()
        op = mailer.load_op(self.email, op_id)
        op["state"] = "sending"  # a crash left it mid-flight
        mailer.save_op(self.email, op)
        _, text = self.run_cli(TODAY, "send", op_id)
        self.assertIn("verify", text)
        self.google.searches["rfc822msgid"] = [{"id": "g-3"}]
        self.run_cli(TODAY, "verify", op_id)
        self.assertEqual(self.ops()[0]["state"], "sent")

    def test_concurrent_sends_are_locked_out(self) -> None:
        op_id = self.approved_op()
        mailer.write_json(self.email / ".lock", {"pid": os.getpid(), "started": mailer.now_stamp()})
        code, text = self.run_cli(TODAY, "send", op_id)
        self.assertEqual(code, 1)
        self.assertIn("Another send is running", text)
        self.assertEqual(self.ops()[0]["state"], "queued")

    def test_stale_lock_is_taken_over(self) -> None:
        op_id = self.approved_op()
        mailer.write_json(self.email / ".lock", {"pid": -1, "started": "2020-01-01T00:00:00"})
        code, _ = self.run_cli(TODAY, "send", op_id)
        self.assertEqual(code, 0)
        self.assertEqual(self.ops()[0]["state"], "sent")

    def test_a_send_already_in_the_mailbox_is_not_repeated(self) -> None:
        # The person wrote to this address by hand before the tool existed.
        self.google.searches["in:sent to:jobs@acme.example"] = [{"id": "old"}]
        op_id = self.approved_op()
        _, text = self.run_cli(TODAY, "send", op_id)
        self.assertIn("already has sent mail", text)
        self.assertEqual(self.ops()[0]["state"], "queued")


class TestAttachments(MailerCase):
    def setUp(self) -> None:
        super().setUp()
        self.add_contact()
        self.cv = self.my / "cv" / "cv.pdf"
        self.cv.parent.mkdir(parents=True)
        self.cv.write_bytes(PDF_BYTES)

    def test_only_approved_files_are_sent(self) -> None:
        code, text = self.queue(attach="cv-main")
        op_id = self.queued_id(text)
        self.run_cli(TODAY, "approve", op_id)
        _, text = self.run_cli(TODAY, "send", op_id)
        self.assertIn("No approved attachment", text)

    def test_approved_attachment_goes_out(self) -> None:
        self.run_cli(TODAY, "policy", "attach", "--key", "cv-main", "--file", str(self.cv))
        code, text = self.queue(attach="cv-main")
        op_id = self.queued_id(text)
        self.run_cli(TODAY, "approve", op_id)
        code, _ = self.run_cli(TODAY, "send", op_id)
        self.assertEqual(self.ops()[0]["state"], "sent")

    def test_a_changed_file_is_refused_until_reapproved(self) -> None:
        self.run_cli(TODAY, "policy", "attach", "--key", "cv-main", "--file", str(self.cv))
        self.cv.write_bytes(PDF_BYTES + b" edited")
        code, text = self.queue(attach="cv-main")
        op_id = self.queued_id(text)
        self.run_cli(TODAY, "approve", op_id)
        _, text = self.run_cli(TODAY, "send", op_id)
        self.assertIn("checksum mismatch", text)
        self.assertNotEqual(self.ops()[0]["state"], "sent")

    def test_a_traversal_path_in_the_policy_cannot_escape_my(self) -> None:
        # Only `policy attach` writes entries in normal use, but a hand-written entry whose
        # path climbs out of my/ with .. must still be caught at send time.
        outside = Path(self._tmp.name) / "smuggled.pdf"
        outside.write_bytes(PDF_BYTES)
        sneaky = str(self.my / "cv" / ".." / ".." / "smuggled.pdf")
        policy = mailer.read_json(self.email / "policy.json")
        policy["attachments"] = {"cv-main": {"path": sneaky, "sha256": hashlib.sha256(PDF_BYTES).hexdigest()}}
        mailer.write_json(self.email / "policy.json", policy)
        op_id = self.queued_id(self.queue(attach="cv-main")[1])
        self.run_cli(TODAY, "approve", op_id)
        _, text = self.run_cli(TODAY, "send", op_id)
        self.assertIn("outside my/", text)
        self.assertNotEqual(self.ops()[0]["state"], "sent")

    def test_files_outside_my_or_not_pdf_are_refused(self) -> None:
        outside = Path(self._tmp.name) / "elsewhere.pdf"
        outside.write_bytes(PDF_BYTES)
        code, text = self.run_cli(TODAY, "policy", "attach", "--key", "x", "--file", str(outside))
        self.assertEqual(code, 1)
        self.assertIn("inside my/", text)
        not_pdf = self.my / "notes.txt"
        not_pdf.write_text("hi")
        code, text = self.run_cli(TODAY, "policy", "attach", "--key", "x", "--file", str(not_pdf))
        self.assertEqual(code, 1)


class TestFollowUps(MailerCase):
    def setUp(self) -> None:
        super().setUp()
        self.add_contact()
        _, text = self.queue(template="tpl-apply", body="Hello, I am applying for Designer.")
        self.op_id = self.queued_id(text)
        self.run_cli(TODAY, "send", self.op_id)

    def test_too_early_gets_nothing(self) -> None:
        _, text = self.run_cli("2026-01-13", "followup", "due")
        self.assertIn("No follow-ups are due", text)

    def test_due_after_the_wait_unless_they_replied(self) -> None:
        _, text = self.run_cli("2026-01-20", "followup", "due")
        self.assertIn("due", text)
        self.assertIn(self.op_id, text)
        self.google.searches["from:jobs@acme.example"] = [{"id": "reply-1"}]
        _, text = self.run_cli("2026-01-21", "followup", "due")
        self.assertIn("they replied", text)
        self.assertTrue(mailer.load_op(self.email, self.op_id)["replied"])

    def test_follow_up_queue_is_gated(self) -> None:
        code, text = self.run_cli(
            "2026-01-13", "queue", "--follow-up-of", self.op_id, "--body", "Still interested.",
            "--no-reply-checked", "searched the mailbox",
        )  # fmt: skip
        self.assertEqual(code, 3)
        self.assertIn("waits", text)
        code, text = self.run_cli("2026-01-20", "queue", "--follow-up-of", self.op_id, "--body", "Still interested.")
        self.assertEqual(code, 3)
        self.assertIn("no reply", text.lower())

    def test_the_whole_follow_up_path_and_its_ceiling(self) -> None:
        code, text = self.run_cli(
            "2026-01-20", "queue", "--follow-up-of", self.op_id, "--body", "Still interested in Designer.",
            "--no-reply-checked", "followup due found no reply", "--template", "tpl-follow",
        )  # fmt: skip
        self.assertEqual(code, 0, text)
        follow_id = self.queued_id(text)
        self.run_cli("2026-01-20", "send", follow_id)
        parent = mailer.load_op(self.email, self.op_id)
        self.assertEqual(parent["followups_sent"], 1)
        sent = mailer.load_op(self.email, follow_id)
        self.assertEqual(sent["in_reply_to"], parent["message_id"])
        self.assertEqual(sent["subject"], "Re: Application: Designer")
        _, text = self.run_cli("2026-02-02", "followup", "due")
        self.assertIn("No follow-ups are due", text)
        code, text = self.run_cli(
            "2026-02-02", "queue", "--follow-up-of", self.op_id, "--body", "One more.",
            "--no-reply-checked", "checked",
        )  # fmt: skip
        self.assertEqual(code, 3)
        self.assertIn("the policy allows 1", text)

    def test_rejection_stops_follow_ups(self) -> None:
        self.run_cli(TODAY, "suppress", "add", "jobs@acme.example", "--reason", "rejected us")
        _, text = self.run_cli("2026-01-20", "followup", "due")
        self.assertIn("No follow-ups are due", text)

    def queue_followup(self, day: str = "2026-01-20") -> str:
        code, text = self.run_cli(
            day, "queue", "--follow-up-of", self.op_id, "--body", "Still interested in Designer.",
            "--no-reply-checked", "checked", "--template", "tpl-follow",
        )  # fmt: skip
        self.assertEqual(code, 0, text)
        return self.queued_id(text)

    def test_the_ceiling_also_holds_at_send_time(self) -> None:
        # Both pass the queue gate while followups_sent is still 0; the send gate must stop the second.
        first, second = self.queue_followup(), self.queue_followup()
        _, text = self.run_cli("2026-01-20", "send", "--due")
        states = sorted(mailer.load_op(self.email, op)["state"] for op in (first, second))
        self.assertEqual(states, ["queued", "sent"])
        self.assertIn("the policy allows 1 follow-up", text)
        self.assertEqual(mailer.load_op(self.email, self.op_id)["followups_sent"], 1)

    def test_a_reply_between_queue_and_send_stops_the_follow_up(self) -> None:
        follow = self.queue_followup()
        self.run_cli("2026-01-21", "replied", self.op_id)
        _, text = self.run_cli("2026-01-21", "send", follow)
        self.assertIn("replied", text)
        self.assertEqual(mailer.load_op(self.email, follow)["state"], "queued")

    def test_verify_confirming_a_follow_up_counts_it_on_the_parent(self) -> None:
        follow = self.queue_followup()
        self.google.send_response = socket.timeout("no answer")
        self.run_cli("2026-01-20", "send", follow)
        self.google.searches["rfc822msgid"] = [{"id": "g-6"}]
        self.run_cli("2026-01-20", "verify", follow)
        self.assertEqual(mailer.load_op(self.email, follow)["state"], "sent")
        self.assertEqual(mailer.load_op(self.email, self.op_id)["followups_sent"], 1)


class TestBounces(MailerCase):
    def test_bounce_is_found_blocked_and_reported(self) -> None:
        self.add_contact()
        _, text = self.queue(template="tpl-apply", body="Hello, I am applying for Designer.")
        op_id = self.queued_id(text)
        self.run_cli(TODAY, "send", op_id)
        self.google.searches["mailer-daemon"] = [{"id": "bounce-1"}]
        _, text = self.run_cli("2026-01-11", "bounces")
        self.assertIn("Bounced", text)
        self.assertEqual(mailer.load_op(self.email, op_id)["delivery"], "bounced")
        self.assertTrue(mailer.suppressed(self.email, "jobs@acme.example"))
        _, text = self.run_cli("2026-01-20", "followup", "due")
        self.assertIn("No follow-ups are due", text)

    def test_send_only_scope_says_what_it_cannot_do(self) -> None:
        self.write_token(scopes=("send-only",))
        code, text = self.run_cli(TODAY, "bounces")
        self.assertEqual(code, 1)
        self.assertIn("read scope", text)


if __name__ == "__main__":
    unittest.main()
