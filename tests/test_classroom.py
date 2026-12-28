"""核对随包课堂数据。切换到自选批次后请先运行 run_demo.py 恢复原样。"""
import json
import sys
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup

import run_demo
from backend import views
from dashboard.export_offline import replay


class ClassroomTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = views.study()
        cls.repos = views.repositories()
        cls.paired = views.comparison()
        cls.charts = views.charts()

    def test_no_args_finds_all_input_files(self):
        with patch.object(sys, "argv", ["run_demo.py"]):
            options = run_demo.arguments()
        self.assertEqual(options.pilot, run_demo.CLASS)
        self.assertTrue(options.baseline.is_file())
        self.assertTrue(options.details.is_file())

    def test_language_and_memberships(self):
        self.assertEqual(self.study["repositories"], 2000)
        self.assertEqual(len({r["repo_url"].casefold() for r in self.repos}), 2000)
        self.assertEqual(sum(len(r["sample_topics"].split("|")) for r in self.repos), 2500)
        self.assertEqual(sum("|" in r["sample_topics"] for r in self.repos), 378)
        python = [r for r in self.repos if r["language"] == "Python"]
        self.assertEqual(len(python), self.study["python_count"])
        self.assertEqual(len(python), 961)
        self.assertEqual(sum("llm" in r["sample_topics"].split("|") for r in python), 151)
        self.assertEqual(self.study["active_30_days"], 912)

    def test_two_observations_have_different_sources(self):
        self.assertEqual(self.study["topic_dates"], ["2026-12-07"] * 2)
        self.assertEqual(self.study["detail_dates"], ["2026-12-09"] * 2)
        self.assertEqual(self.study["fork_stars_pairs"], 8)
        self.assertEqual(self.study["created_count"], 8)
        detail = [r for r in self.repos if "pair_stars" in r]
        self.assertEqual(len(detail), 8)
        ranking = views.replay_rows("ranking")
        self.assertEqual(len(ranking), 5)
        self.assertEqual((ranking[0]["repo_name"], ranking[0]["stars"]), ("ECC", 317751))
        self.assertEqual(self.charts["star_top5"]["series"][0]["data"][-1], ranking[0]["stars"])
        points = self.charts["stars_forks"]["series"][0]["data"]
        self.assertEqual(len(points), 8)
        self.assertEqual(next(p["value"] for p in points if p["name"] == "ECC"), [319752, 46828])

    def test_snapshot_coverage(self):
        self.assertEqual(self.paired["matched"], 1000)
        self.assertEqual(self.paired["stars_comparable"], 1000)
        self.assertEqual(self.paired["forks_comparable"], 0)
        self.assertEqual(self.paired["followup_only"], 1000)
        self.assertEqual(self.paired["baseline_only"], 0)
        self.assertEqual(self.paired["total_change"], 10888)
        first = self.paired["top_star_gains"][0]
        self.assertEqual((first["repository"], first["change"]), ("stablyai/orca", 912))
        self.assertEqual(self.paired["top_star_gains"][4]["change"], 304)

    def test_replay_uses_observed_records(self):
        frames = replay("sample", views.ROOT)
        self.assertEqual(len(frames), 60)
        self.assertEqual(len({x["repo_url"] for x in frames}), 60)
        self.assertEqual(frames[-1]["stats"]["tps"], 4.0)
        self.assertEqual(sum(f["stats"]["anomaly"] for f in frames), 7)
        self.assertEqual(len(replay("ranking", views.ROOT)), 5)
        with self.assertRaises(ValueError):
            views.replay_rows("unknown")

    def test_all_chart_outputs_and_counts(self):
        self.assertEqual(len(self.charts), 10)
        for name in self.charts:
            path = views.ROOT / "dashboard/generated" / (name + ".html")
            self.assertIn("../static/echarts.min.js", path.read_text(encoding="utf-8"))
        self.assertEqual(sum(len(group["data"]) for group in self.charts["clusters"]["series"]), 2000)
        self.assertEqual(len(self.charts["activity_timeline"]["options"]), 3)

    def test_single_file_mirrors_served_data_and_scripts(self):
        html = (views.ROOT / "Open.html").read_text(encoding="utf-8")
        page = BeautifulSoup(html, "html.parser")
        self.assertFalse(page.select("script[src], link[rel=stylesheet], iframe"))
        self.assertEqual(html.count('id="credits"'), 1)
        self.assertEqual(len(page.select("script:not([type])")), 6)
        data = json.loads(page.select_one("#offline-data").string)
        self.assertEqual(data["repositories"], self.repos)
        self.assertEqual(data["comparison"], self.paired)
        self.assertEqual(data["study"], self.study)
        self.assertEqual(data["charts"], self.charts)
        self.assertEqual(data["streams"]["sample"], replay("sample", views.ROOT))


if __name__ == "__main__":
    unittest.main()
