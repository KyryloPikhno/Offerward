"""Tests for the tools. Standard library only, no network.

python3 -m unittest discover -s tests
"""

from __future__ import annotations

import contextlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import cv  # noqa: E402
import metrics  # noqa: E402
import scan  # noqa: E402
import tracker  # noqa: E402


class TrackerCase(unittest.TestCase):
    """Runs tracker commands against a temporary folder with a fixed 'today'."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.data = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.addCleanup(os.environ.pop, "JOBSEARCH_TODAY", None)
        self.run_cli("2026-01-05", "init")

    def run_cli(self, day: str, *argv: str) -> tuple[int, str]:
        """Run one tracker command. Returns (exit code, printed text)."""
        os.environ["JOBSEARCH_TODAY"] = day
        out = io.StringIO()
        code = 0
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                tracker.main(["--data", str(self.data), *argv])
            except SystemExit as exit_:
                code = exit_.code if isinstance(exit_.code, int) else 1
                if isinstance(exit_.code, str):
                    out.write(exit_.code)
        return code, out.getvalue()

    def add(self, day: str, company: str, role: str, url: str, *extra: str) -> tuple[int, str]:
        return self.run_cli(day, "add", "--company", company, "--role", role, "--url", url, "--source", "test", *extra)

    def row(self, app_id: str) -> dict:
        return tracker.find_row(tracker.load_apps(self.data), app_id)


class TestNormalisation(unittest.TestCase):
    def test_url_ignores_tracking_and_www(self) -> None:
        a = tracker.normalize_url("https://www.acme.com/jobs/123/?utm_source=li&ref=x")
        b = tracker.normalize_url("http://acme.com/jobs/123")
        self.assertEqual(a, b)

    def test_url_keeps_identifying_query(self) -> None:
        a = tracker.normalize_url("https://acme.com/careers?gh_jid=111")
        b = tracker.normalize_url("https://acme.com/careers?gh_jid=222")
        self.assertNotEqual(a, b)

    def test_linkedin_links_reduce_to_job_id(self) -> None:
        a = tracker.normalize_url("https://www.linkedin.com/jobs/view/4000000001/?trk=abc")
        b = tracker.normalize_url("https://linkedin.com/jobs/search/?currentJobId=4000000001&start=25")
        self.assertEqual(a, b)

    def test_company_suffixes_are_ignored(self) -> None:
        self.assertEqual(tracker.normalize_company("ACME, Inc."), tracker.normalize_company("Acme GmbH"))

    def test_words_work_in_any_alphabet(self) -> None:
        self.assertEqual(tracker.words("Розробник ПЗ, C++ / C#"), {"розробник", "пз", "c++", "c#"})
        self.assertEqual(tracker.normalize_company("Société Générale S.A."), "société générale")
        self.assertEqual(tracker.normalize_company("Przykład Sp. z o.o."), "przykład")
        self.assertEqual(tracker.normalize_company("Group AS"), "group as")
        self.assertTrue(tracker.similar_role("Аналітик даних", "аналітик даних"))

    def test_similar_role_tolerates_word_order_only(self) -> None:
        self.assertTrue(tracker.similar_role("Senior Data Analyst", "Data Analyst Senior"))
        self.assertFalse(tracker.similar_role("Senior Data Analyst", "Junior Data Analyst"))


class TestTracker(TrackerCase):
    def test_duplicate_link_is_refused(self) -> None:
        code, _ = self.add("2026-01-05", "Acme", "Designer", "https://acme.com/jobs/1")
        self.assertEqual(code, 0)
        code, text = self.add("2026-01-06", "Acme", "Designer", "https://www.acme.com/jobs/1/?utm_source=x")
        self.assertEqual(code, 3)
        self.assertIn("Already in the tracker", text)
        self.assertEqual(len(tracker.load_apps(self.data)), 1)

    def test_same_company_and_title_is_refused_unless_forced(self) -> None:
        self.add("2026-01-05", "Acme Ltd", "Product Designer", "https://acme.com/jobs/1")
        code, _ = self.add("2026-01-06", "Acme", "Product Designer", "https://boards.example/acme/9")
        self.assertEqual(code, 3)
        code, _ = self.add("2026-01-06", "Acme", "Product Designer", "https://boards.example/acme/9", "--force")
        self.assertEqual(code, 0)

    def test_apply_then_stage_sets_dates(self) -> None:
        self.add("2026-01-05", "Acme", "Designer", "https://acme.com/jobs/1")
        self.run_cli("2026-01-06", "apply", "A001", "--channel", "company-site")
        self.run_cli("2026-01-12", "stage", "A001", "screening")
        row = self.row("A001")
        self.assertEqual(row["applied_date"], "2026-01-06")
        self.assertEqual(row["response_date"], "2026-01-12")
        self.assertEqual((row["stage"], row["outcome"]), ("screening", "open"))

    def test_stage_cannot_move_backwards(self) -> None:
        self.add("2026-01-05", "Acme", "Designer", "https://acme.com/jobs/1")
        self.run_cli("2026-01-06", "apply", "A001")
        self.run_cli("2026-01-12", "stage", "A001", "interview")
        code, text = self.run_cli("2026-01-13", "stage", "A001", "applied")
        self.assertEqual(code, 1)
        self.assertIn("only moves forward", text)
        self.assertEqual(self.row("A001")["stage"], "interview")

    def test_rejection_keeps_the_stage_reached(self) -> None:
        self.add("2026-01-05", "Acme", "Designer", "https://acme.com/jobs/1")
        self.run_cli("2026-01-06", "apply", "A001")
        self.run_cli("2026-01-12", "stage", "A001", "interview", "--next", "wait", "--next-date", "2026-01-15")
        self.run_cli("2026-01-16", "close", "A001", "rejected", "--reason", "another candidate")
        row = self.row("A001")
        self.assertEqual((row["stage"], row["outcome"]), ("interview", "rejected"))
        self.assertEqual(row["next_action"], "")

    def test_skip_records_the_reason(self) -> None:
        self.run_cli(
            "2026-01-05",
            "skip",
            "--company",
            "Beta",
            "--role",
            "Designer",
            "--url",
            "https://beta.io/j/1",
            "--source",
            "test",
            "--reason",
            "on-site only",
        )
        row = self.row("A001")
        self.assertEqual((row["outcome"], row["reason"]), ("skipped", "on-site only"))

    def test_set_validates_fields(self) -> None:
        self.add("2026-01-05", "Acme", "Designer", "https://acme.com/jobs/1")
        code, _ = self.run_cli("2026-01-05", "set", "A001", "stage=nonsense")
        self.assertEqual(code, 1)
        code, _ = self.run_cli("2026-01-05", "set", "A001", "applied_date=yesterday")
        self.assertEqual(code, 1)
        code, _ = self.run_cli("2026-01-05", "set", "A001", "salary=60k, B2B")
        self.assertEqual(code, 0)
        self.assertEqual(self.row("A001")["salary"], "60k, B2B")

    def test_values_with_commas_and_quotes_survive(self) -> None:
        self.add("2026-01-05", 'Acme "Labs", Inc.', "Designer, Senior", "https://acme.com/jobs/1")
        self.run_cli("2026-01-05", "note", "A001", 'said "call me", then left')
        row = self.row("A001")
        self.assertEqual(row["company"], 'Acme "Labs", Inc.')
        self.assertIn('said "call me", then left', row["notes"])

    def test_each_write_leaves_a_backup(self) -> None:
        self.add("2026-01-05", "Acme", "Designer", "https://acme.com/jobs/1")
        self.run_cli("2026-01-06", "apply", "A001")
        self.assertTrue(list((self.data / ".backups").glob("applications-*.csv")))

    def test_commands_fail_cleanly_without_a_tracker(self) -> None:
        with tempfile.TemporaryDirectory() as empty:
            out = io.StringIO()
            with contextlib.redirect_stderr(out), self.assertRaises(SystemExit) as raised:
                tracker.main(["--data", empty, "list"])
            self.assertIn("init", str(raised.exception.code))


class TestDue(TrackerCase):
    def due(self, day: str) -> dict:
        os.environ["JOBSEARCH_TODAY"] = day
        return tracker.due_items(tracker.load_apps(self.data))

    def test_follow_up_after_a_week_then_ghosted_after_a_month(self) -> None:
        self.add("2026-01-05", "Acme", "Designer", "https://acme.com/jobs/1")
        self.run_cli("2026-01-05", "apply", "A001")
        self.assertFalse(self.due("2026-01-08")["follow_up"])
        self.assertEqual(len(self.due("2026-01-12")["follow_up"]), 1)
        self.run_cli("2026-01-12", "followup", "A001")
        self.assertFalse(self.due("2026-01-13")["follow_up"])
        self.assertEqual(len(self.due("2026-01-20")["follow_up"]), 1)
        self.assertEqual(len(self.due("2026-02-15")["ghost"]), 1)

    def test_live_process_without_a_next_step_is_flagged(self) -> None:
        self.add("2026-01-05", "Acme", "Designer", "https://acme.com/jobs/1")
        self.run_cli("2026-01-05", "apply", "A001")
        self.run_cli("2026-01-09", "stage", "A001", "screening")
        self.assertEqual(len(self.due("2026-01-10")["no_next_step"]), 1)
        self.run_cli("2026-01-10", "next", "A001", "call with the manager", "--date", "2026-01-14")
        self.assertFalse(self.due("2026-01-11")["no_next_step"])
        self.assertEqual(len(self.due("2026-01-14")["overdue"]), 1)

    def test_closed_rows_are_never_due(self) -> None:
        self.add("2026-01-05", "Acme", "Designer", "https://acme.com/jobs/1")
        self.run_cli("2026-01-05", "apply", "A001")
        self.run_cli("2026-01-07", "close", "A001", "rejected")
        self.assertFalse(any(self.due("2026-03-01").values()))


class TestMetrics(TrackerCase):
    def build(self) -> None:
        """Thirty cold applications with one conversation, five referrals with four."""
        for i in range(1, 31):
            self.add("2026-01-05", f"Cold {i}", "Designer", f"https://cold.example/{i}", "--score", "4")
            self.run_cli("2026-01-06", "apply", f"A{i:03d}", "--channel", "easy-apply")
        self.run_cli("2026-01-12", "stage", "A001", "screening", "--next", "wait")
        self.run_cli("2026-01-10", "close", "A002", "rejected", "--reason", "no reason given")
        for i in range(31, 36):
            self.add("2026-01-05", f"Warm {i}", "Designer", f"https://warm.example/{i}")
            self.run_cli("2026-01-06", "apply", f"A{i:03d}", "--channel", "referral")
        for i in range(31, 35):
            self.run_cli("2026-01-13", "stage", f"A{i:03d}", "screening", "--next", "wait")
        self.run_cli("2026-01-20", "stage", "A031", "interview", "--next", "wait")
        self.run_cli(
            "2026-01-05",
            "skip",
            "--company",
            "Nope",
            "--role",
            "Designer",
            "--url",
            "https://nope.example/1",
            "--source",
            "test",
            "--reason",
            "on-site only",
        )

    def compute(self, day: str = "2026-01-26") -> dict:
        os.environ["JOBSEARCH_TODAY"] = day
        return metrics.compute(self.data, None, None)

    def test_funnel_counts(self) -> None:
        self.build()
        m = self.compute()
        funnel = dict(m["funnel"])
        self.assertEqual(funnel["Looked at"], 36)
        self.assertEqual(funnel["Applied"], 35)
        self.assertEqual(funnel["Got any reply"], 6)
        self.assertEqual(funnel["Talked to a person"], 5)
        self.assertEqual(funnel["Interview"], 1)
        self.assertEqual(m["totals"]["skipped"], 1)
        self.assertEqual(m["totals"]["rejected"], 1)

    def test_channels_are_compared(self) -> None:
        self.build()
        m = self.compute()
        by_name = {g["name"]: g for g in m["by_channel"]}
        self.assertEqual((by_name["easy-apply"]["applied"], by_name["easy-apply"]["talks"]), (30, 1))
        self.assertEqual((by_name["referral"]["applied"], by_name["referral"]["talks"]), (5, 4))
        titles = [d["title"] for d in m["diagnosis"]]
        self.assertIn("Warm channels convert far better than cold ones", titles)

    def test_small_samples_are_called_out(self) -> None:
        self.add("2026-01-05", "Acme", "Designer", "https://acme.com/jobs/1")
        self.run_cli("2026-01-06", "apply", "A001", "--channel", "platform")
        m = self.compute()
        self.assertEqual(m["diagnosis"][0]["title"], "Too early to judge the rates")

    def test_missing_channel_is_reported_as_a_data_gap(self) -> None:
        self.add("2026-01-05", "Acme", "Designer", "https://acme.com/jobs/1")
        self.run_cli("2026-01-06", "apply", "A001")
        self.assertTrue(any("no channel" in q for q in self.compute()["quality"]))

    def test_every_output_format_renders(self) -> None:
        self.build()
        m = self.compute()
        self.assertIn("## Funnel", metrics.markdown(m))
        self.assertIn("<h1>Job search report</h1>", metrics.render_html(m))
        self.assertIn("Applied 35", metrics.brief(m))

    def test_empty_tracker_does_not_crash(self) -> None:
        m = self.compute()
        self.assertEqual(m["totals"]["applied"], 0)
        self.assertIn("No applications", metrics.markdown(m))
        self.assertIn("Job search report", metrics.render_html(m))


class TestScanFilters(TrackerCase):
    """The filters are tested on canned vacancies; no feed is contacted."""

    JOBS = [
        ("Acme", "Senior Product Designer", "Remote, Europe", "https://acme.com/jobs/1"),
        ("Acme", "Junior Product Designer", "Remote, Europe", "https://acme.com/jobs/2"),
        ("Beta", "Product Designer", "New York, US only", "https://beta.io/jobs/1"),
        ("Gamma", "Backend Engineer", "Remote, Europe", "https://gamma.dev/jobs/1"),
        ("Delta", "Product Designer", "Madrid, Spain", "https://delta.es/jobs/1"),
        ("Delta", "Designer, Product", "Madrid, Spain", "https://delta.es/jobs/1-copy"),
    ]
    CONFIG = {
        "title_any": ["product designer", "designer"],
        "title_none": ["junior"],
        "location_any": ["remote", "europe", "spain"],
        "location_none": ["us only"],
        "feeds": ["canned"],
    }

    def setUp(self) -> None:
        super().setUp()
        jobs = [scan.job(c, t, loc, url, "canned", "2026-01-04") for c, t, loc, url in self.JOBS]
        scan.FEEDS["canned"] = lambda cfg: [dict(j) for j in jobs]
        self.addCleanup(scan.FEEDS.pop, "canned", None)

    def titles(self, keep_known: bool = False) -> list[str]:
        os.environ["JOBSEARCH_TODAY"] = "2026-01-06"
        found, _ = scan.run(dict(self.CONFIG), keep_known, self.data)
        return sorted(f"{j['company']}: {j['title']}" for j in found)

    def test_title_and_location_rules(self) -> None:
        self.assertEqual(self.titles(), ["Acme: Senior Product Designer", "Delta: Product Designer"])

    def test_vacancies_in_the_tracker_are_dropped(self) -> None:
        self.add("2026-01-05", "Acme Inc", "Senior Product Designer", "https://elsewhere.example/1")
        self.assertEqual(self.titles(), ["Delta: Product Designer"])
        self.assertIn("Acme: Senior Product Designer", self.titles(keep_known=True))

    def test_old_vacancies_are_dropped(self) -> None:
        os.environ["JOBSEARCH_TODAY"] = "2026-03-01"
        found, _ = scan.run({**self.CONFIG, "max_age_days": 14}, False, self.data)
        self.assertEqual(found, [])

    def test_a_failing_source_does_not_stop_the_scan(self) -> None:
        def broken(cfg: dict) -> list[dict]:
            raise RuntimeError("feed is down")

        scan.FEEDS["broken"] = broken
        self.addCleanup(scan.FEEDS.pop, "broken", None)
        os.environ["JOBSEARCH_TODAY"] = "2026-01-06"
        found, notes = scan.run({**self.CONFIG, "feeds": ["canned", "broken", "unknown"]}, False, self.data)
        self.assertEqual(len(found), 2)
        self.assertTrue(any("broken: failed" in n for n in notes))
        self.assertTrue(any("unknown feed" in n for n in notes))


class TestCv(unittest.TestCase):
    SOURCE = "\n".join(
        [
            "# Alex Rivera",
            "Senior Product Designer",
            "alex@example.com | Madrid | [site](https://alex.example)",
            "",
            "## Experience",
            "### Designer — Northwind | 2022 – present",
            "- Cut failed payments from **9%** to 4% & kept it there",
            "* Mentored *two* designers",
            "",
            "## Skills",
            "**Design:** Figma, prototyping",
            "**Research:** interviews",
        ]
    )

    def setUp(self) -> None:
        self.page = cv.convert(self.SOURCE, "A4")

    def test_header_block(self) -> None:
        self.assertIn("<h1>Alex Rivera</h1>", self.page)
        self.assertIn('<p class="headline">Senior Product Designer</p>', self.page)
        self.assertIn(
            '<p class="contact">alex@example.com | Madrid | <a href="https://alex.example">site</a></p>', self.page
        )

    def test_title_line_with_separators_is_still_the_headline(self) -> None:
        page = cv.convert("# Sam Lee\nBackend Engineer | AWS Certified\nsam@example.com\nBerlin / Remote EU", "A4")
        self.assertIn('<p class="headline">Backend Engineer | AWS Certified</p>', page)
        self.assertIn('<p class="contact">sam@example.com</p>', page)
        self.assertIn('<p class="contact">Berlin / Remote EU</p>', page)

    def test_contacts_right_after_the_name_are_not_a_headline(self) -> None:
        page = cv.convert("# Sam Lee\nsam@example.com | Berlin", "A4")
        self.assertIn('<p class="contact">sam@example.com | Berlin</p>', page)

    def test_position_splits_title_and_dates(self) -> None:
        self.assertIn('<h3>Designer — Northwind <span class="when">| 2022 – present</span></h3>', self.page)

    def test_accent_and_font_follow_their_cv(self) -> None:
        page = cv.convert(self.SOURCE, "A4", accent="#8b2e3c", font="Georgia")
        self.assertIn("a { color: #8b2e3c; }", page)
        self.assertIn('font: 10.5pt/1.5 "Georgia", "Helvetica Neue"', page)
        self.assertNotIn("#8b2e3c", self.page)

    def test_unsafe_style_values_are_refused(self) -> None:
        for accent, font in (("red; } body { display: none", None), (None, 'Georgia"; } * {')):
            with self.assertRaises(ValueError):
                cv.convert(self.SOURCE, "A4", accent=accent, font=font)

    def test_bullets_lose_their_marker_and_keep_formatting(self) -> None:
        self.assertIn("<li>Cut failed payments from <strong>9%</strong> to 4% &amp; kept it there</li>", self.page)
        self.assertIn("<li>Mentored <em>two</em> designers</li>", self.page)
        self.assertEqual(self.page.count("<ul>"), 1)

    def test_each_line_stays_on_its_own_line(self) -> None:
        self.assertIn("<p><strong>Design:</strong> Figma, prototyping</p>", self.page)
        self.assertIn("<p><strong>Research:</strong> interviews</p>", self.page)

    def test_markup_in_the_source_is_escaped(self) -> None:
        page = cv.convert("# A <script>alert(1)</script>", "A4")
        self.assertNotIn("<script>", page)


if __name__ == "__main__":
    unittest.main()
