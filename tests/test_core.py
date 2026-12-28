"""只用内存中的数据和临时文件测试关键计算。"""
import io
import json
import sys
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from bs4 import BeautifulSoup
import pandas as pd

from analysis.snapshot_compare import compare, load_snapshot
from backend.stream_analysis import StreamAnalysis
from dashboard.export_offline import inline_json
import run_demo
from spider.parse_sample import parse_topic, enrich_repo


class SnapshotTests(unittest.TestCase):
    def read(self, content):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.csv"
            path.write_text(content, encoding="utf-8-sig")
            return load_snapshot(path)

    def test_invalid_data_has_specific_message(self):
        cases = [
            ("", "空文件"),
            ("repo_url,snapshot_time\n", "只有列名"),
            ("stars,snapshot_time\n20,2026-12-07\n", "缺少列 repo_url"),
            ("repo_url,snapshot_time\n,2026-12-07\n", "缺少有效仓库 URL"),
            ("repo_url,snapshot_time\nhttps://github.com/a/b,unknown\n", "无效采集时间"),
            ("repo_url,snapshot_time\nhttps://github.com/A/B/,2026-12-07\n"
             "https://github.com/a/b,2026-12-07\n", "重复仓库"),
        ]
        for text, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                self.read(text)

    def test_pair_by_url_missing_is_not_zero(self):
        first = self.read("repo_url,snapshot_time,stars,forks\n"
                          "https://github.com/A/B/,2026-12-06,18,0\n"
                          "https://github.com/n/d,2026-12-06,2,5\n")
        second = self.read("repo_url,snapshot_time,stars,forks\n"
                           "https://github.com/a/b,2026-12-07,17,3\n"
                           "https://github.com/other/b,2026-12-07,7,\n")
        result = compare(first, second).set_index("repo_key")
        matched = result.loc["https://github.com/a/b"]
        self.assertEqual(matched.stars_delta, -1)
        self.assertEqual(matched.forks_delta, 3)
        self.assertTrue(pd.isna(matched.open_issues_delta))
        self.assertTrue(pd.isna(matched.updated_at_changed))
        self.assertEqual(len(result), 3)
        self.assertEqual(result["stars_delta"].count(), 1)
        with self.assertRaisesRegex(ValueError, "晚于"):
            compare(second, first)

    def test_invalid_counts_remain_unknown(self):
        record = self.read("repo_url,snapshot_time,stars,forks,open_issues\n"
                           "https://github.com/a/b,2026-12-07,abc,-2,1.2\n")
        self.assertTrue(record[["stars", "forks", "open_issues"]].isna().all().all())


class StreamTests(unittest.TestCase):
    def test_five_second_boundary(self):
        stats = StreamAnalysis()
        result = [stats.record(k, now=k) for k in range(6)]
        self.assertEqual([r["tps"] for r in result], [0.2, 0.4, 0.6, 0.8, 1.0, 1.0])
        self.assertEqual(result[-1]["window_count"], 5)
        self.assertEqual(result[-1]["mean_stars"], 3)
        self.assertEqual(stats.record(12, now=11)["window_count"], 1)

    def test_outlier_uses_history_only(self):
        stats = StreamAnalysis()
        for i in range(3):
            self.assertFalse(stats.record(9+i, now=i)["anomaly"])
        new = stats.record(90, now=3)
        self.assertEqual(new["history"], 3)
        self.assertTrue(new["anomaly"])
        self.assertEqual(new["mean_stars"], 30)
        for wrong in ({"size": 2}, {"seconds": 0}):
            with self.assertRaises(ValueError):
                StreamAnalysis(**wrong)


class InputTests(unittest.TestCase):
    def test_two_sources_never_overwrite_each_other(self):
        page = BeautifulSoup(
            '<link rel="canonical" href="https://github.com/topics/llm">'
            '<article><h3><a href="/a/b">b</a></h3>'
            '<span id="repo-stars-counter-star" title="1,203"></span></article>',
            "html.parser",
        )
        records = parse_topic(page)
        record = records["https://github.com/a/b"]
        self.assertEqual(record["stars"], 1203)
        self.assertNotIn("forks", record)
        detail = BeautifulSoup(
            '<meta property="og:url" content="https://github.com/A/B/">'
            '<script data-target="react-app.embeddedData">'
            '{"payload":{"sidebarAbout":{"forksCount":25,"stargazerCount":1215}}}</script>',
            "html.parser",
        )
        enrich_repo(records, detail)
        self.assertEqual((record["stars"], record["detail_stars"], record["forks"]), (1203, 1215, 25))

    def test_inline_data_cannot_close_script(self):
        value = {"name": "</script><p>1</p>"}
        text = inline_json(value)
        self.assertNotIn("<", text)
        self.assertEqual(json.loads(text), value)

    def test_argument_check(self):
        with patch.object(sys, "argv", ["run_demo.py", "topic.html", "--pilot", "other"]):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                run_demo.arguments()
        self.assertEqual(error.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
