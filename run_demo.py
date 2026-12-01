from pathlib import Path
import argparse
import csv
import subprocess
import sys

project = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description="用已保存的网页或主题试采批次生成项目概览")
parser.add_argument("topic_html", nargs="?", type=Path)
parser.add_argument("repo_html", nargs="?", type=Path)
parser.add_argument("--pilot", type=Path, help="包含两份 CSV 的主题试采批次目录")
parser.add_argument("--details", type=Path, help="可选的仓库详情表，按 URL 匹配")
args = parser.parse_args()

if args.pilot and (args.topic_html or args.repo_html):
    parser.error("--pilot 与两个 HTML 路径只能选一种。")

if args.pilot:
    source = args.pilot.resolve() / "repositories.csv"
    memberships = args.pilot.resolve() / "topic_memberships.csv"
    if not source.is_file() or not memberships.is_file():
        parser.error("试采批次应包含 repositories.csv 和 topic_memberships.csv。")
    cleaned = Path("data/processed/topic_pilot_clean.csv")
    source_label = "GitHub 主题首页试采"
else:
    if not args.topic_html or not args.repo_html:
        parser.error("请提供两个本地 HTML 路径，或用 --pilot 指定试采批次。")
    source = memberships = Path("data/raw/offline_sample.csv")
    cleaned = Path("data/processed/offline_sample_clean.csv")
    source_label = "单主题离线样本"


def run_step(script, *arguments):
    # 用同一个虚拟环境运行；有一步失败时，停止后续步骤。
    print(f"正在运行 {script}", flush=True)
    subprocess.run([sys.executable, script, *map(str, arguments)], cwd=project, check=True)


if not args.pilot:
    run_step("spider/parse_sample.py", args.topic_html.resolve(), args.repo_html.resolve())

run_step("analysis/clean.py", source, "--output", cleaned)
with (project / cleaned).open(encoding="utf-8-sig", newline="") as file:
    count = sum(1 for _ in csv.DictReader(file))
subtitle = f"{source_label} · {count} 个去重仓库"

run_step("analysis/language_stats.py", cleaned)
run_step("analysis/star_ranking.py", cleaned)
run_step("analysis/topic_stats.py", memberships)
detail_args = ["--details", args.details.resolve()] if args.details else []
run_step("analysis/study_stats.py", cleaned, "--memberships", memberships, *detail_args)
run_step("dashboard/star_chart.py", "--subtitle", subtitle)
run_step("dashboard/language_chart.py", "--subtitle", subtitle)
run_step("dashboard/topic_charts.py", "--subtitle", subtitle)
run_step("dashboard/study_charts.py")
print("概览页已就绪：dashboard/overview.html")
