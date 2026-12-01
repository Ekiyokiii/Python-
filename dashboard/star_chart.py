import argparse
from pathlib import Path

import pandas as pd
from pyecharts import options as opts
from pyecharts.charts import Bar
from chart_assets import chart_options

ranking = pd.read_csv("data/processed/star_top5.csv", encoding="utf-8-sig")
parser = argparse.ArgumentParser(description="生成 Star 排名图")
parser.add_argument("--subtitle", default="按样本内 Star 数排序")
args = parser.parse_args()

# 横向分类轴默认从下往上排，把第 1 名放在最上面。
ranking = ranking.sort_values("rank", ascending=False)

chart = (
    Bar(init_opts=chart_options())
    .add_xaxis(ranking["repo_name"].tolist())
    .add_yaxis("Stars", ranking["stars"].tolist())
    .reversal_axis()
    .set_series_opts(label_opts=opts.LabelOpts(is_show=False))
    .set_global_opts(
        title_opts=opts.TitleOpts(
            title="GitHub 仓库 Star 前 5 名",
            subtitle=args.subtitle,
        ),
        legend_opts=opts.LegendOpts(is_show=False),
        tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="shadow"),
    )
)

output = Path("dashboard/generated/star_top5.html")
output.parent.mkdir(parents=True, exist_ok=True)
chart.render(str(output))
print(f"已生成 {output}")
