import argparse
from pathlib import Path

import pandas as pd
from pyecharts import options as opts
from pyecharts.charts import Pie
from chart_assets import chart_options

summary = pd.read_csv("data/processed/language_stats.csv", encoding="utf-8-sig")
total = int(summary["count"].sum())
parser = argparse.ArgumentParser(description="生成语言分布图")
parser.add_argument("--subtitle")
args = parser.parse_args()

# 将每种语言和对应的仓库数量配成一组，交给环形图。
language_counts = list(zip(summary["language"], summary["count"]))

chart = (
    Pie(init_opts=chart_options())
    .add("仓库数量", language_counts, radius=["35%", "64%"], center=["40%", "55%"])
    .set_series_opts(label_opts=opts.LabelOpts(is_show=False))
    .set_global_opts(
        title_opts=opts.TitleOpts(
            title="GitHub 仓库语言分布",
            subtitle=args.subtitle or f"{total} 个样本仓库",
        ),
        legend_opts=opts.LegendOpts(
            orient="vertical", pos_right="6%", pos_top="22%"
        ),
        tooltip_opts=opts.TooltipOpts(
            trigger="item", formatter="{b}<br/>{c} 条（{d}%）"
        ),
    )
)

output = Path("dashboard/generated/language_distribution.html")
output.parent.mkdir(parents=True, exist_ok=True)
chart.render(str(output))
print(f"已生成 {output}")
