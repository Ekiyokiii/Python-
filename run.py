from pathlib import Path
import subprocess
import sys
import pandas as pd

root = Path(__file__).resolve().parent
subprocess.run([sys.executable, "clean.py", "repositories.csv", "--output", "clean_data.csv"], cwd=root, check=True)
raw = pd.read_csv(root / "repositories.csv")
clean = pd.read_csv(root / "clean_data.csv")
quality = pd.DataFrame({"清洗前缺失": raw.isna().sum(), "清洗后缺失": clean.isna().sum()})
quality.index.name = "字段"
quality.to_csv(root / "quality.csv", encoding="utf-8-sig")
counts = clean.language.fillna("未标注").value_counts()
langs = counts.rename_axis("主要语言").reset_index(name="仓库数")
langs["占比（%）"] = (100 * langs["仓库数"] / len(clean)).round(2)
langs.to_csv(root / "language_stats.csv", index=False, encoding="utf-8-sig")
days = pd.to_datetime(clean.snapshot_time, utc=True) - pd.to_datetime(clean.updated_at, utc=True)
recent = days.between(pd.Timedelta(0), pd.Timedelta(days=30)).sum()
summary = f"清洗前 {len(raw)} 条，清洗后 {len(clean)} 条。Star 平均数 {clean.stars.mean():,.2f}，中位数 {clean.stars.median():,.0f}。采集前 30 天内更新过的仓库有 {recent} 个。"
print(summary)
html = """<!doctype html><meta charset="utf-8"><title>第三周数据分析</title>
<style>body{font:17px/1.7 system-ui;max-width:860px;margin:40px auto;padding:0 20px;color:#183643}table{width:100%;border-collapse:collapse}td,th{padding:5px 10px;text-align:left;border:1px solid #cadad9}th{background:#daf1ec}h2{color:#176458}</style>
<h1>GitHub AI 项目清洗与探索分析</h1>"""
html += f"<p>{summary}</p><h2>主要语言分布</h2>"
html += langs.head(8).to_html(index=False)
html += "<h2>字段缺失统计</h2>" + quality.to_html()
html += "<p>空值表示未取得数据。语言统计把缺失项单列为未标注。更新间隔按各自的采集时刻计算。</p>"
(root / "results.html").write_text(html, encoding="utf-8")
