from pathlib import Path
import argparse
import subprocess
import sys

project = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description="用本地网页样本生成项目概览")
parser.add_argument("topic_html", type=Path)
parser.add_argument("repo_html", type=Path)
args = parser.parse_args()

steps = [
    ["spider/parse_sample.py", str(args.topic_html.resolve()), str(args.repo_html.resolve())],
    ["analysis/clean.py"],
    ["analysis/language_stats.py"],
    ["analysis/star_ranking.py"],
    ["dashboard/star_chart.py"],
    ["dashboard/language_chart.py"],
]

# 用同一个虚拟环境逐步运行。某一步失败时，停止后续步骤。
for step in steps:
    print(f"正在运行 {step[0]}", flush=True)
    subprocess.run([sys.executable, *step], cwd=project, check=True)

print("概览页已就绪：dashboard/overview.html")