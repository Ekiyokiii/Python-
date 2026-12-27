"""渲染趋势页，直观标出每张图使用的有效样本数。"""

import json
from pathlib import Path

import pandas as pd
from pyecharts import options as opts
from pyecharts.charts import Boxplot, Line, Scatter, Timeline, WordCloud, Bar

from chart_assets import chart_options

processed = Path("data/processed")
output = Path("dashboard/generated")
output.mkdir(parents=True, exist_ok=True)
table = pd.read_csv(processed / "study_repositories.csv", encoding="utf-8-sig")
stats = json.loads((processed / "study_summary.json").read_text(encoding="utf-8"))


def configure(chart, title, subtitle, *, legend=None, **axis_options):
    return chart.set_global_opts(
        title_opts=opts.TitleOpts(title=title, subtitle=subtitle),
        legend_opts=legend or opts.LegendOpts(is_show=False),
        toolbox_opts=opts.ToolboxOpts(feature={
            "saveAsImage": {"title": "保存图片"},
            "restore": {"title": "还原"},
        }),
        tooltip_opts=opts.TooltipOpts(trigger="item"),
        **axis_options,
    )


known_years = table["created_year"].dropna().astype(int).value_counts().sort_index()
creation = Line(init_opts=chart_options())
creation.add_xaxis(known_years.index.astype(str).tolist()).add_yaxis(
    "仓库数", known_years.tolist(), label_opts=opts.LabelOpts(is_show=True),
)
configure(
    creation, "样本仓库创建年份", f"{stats['created_count']} 个仓库有创建时间",
    xaxis_opts=opts.AxisOpts(type_="category"), yaxis_opts=opts.AxisOpts(min_interval=1),
)
creation.render(str(output / "creation_trend.html"))

paired = table.dropna(subset=["pair_stars", "forks"])
scatter = Scatter(init_opts=chart_options())
scatter.add_xaxis(paired["pair_stars"].tolist()).add_yaxis(
    "仓库", paired["forks"].tolist(), label_opts=opts.LabelOpts(is_show=False),
)
correlation = "Pearson r 未估计" if stats["pearson_r"] is None else f"Pearson r = {stats['pearson_r']:.3f}"
configure(
    scatter, "Star 与 Fork 样本散点", f"{len(paired)} 个详情样本 · {correlation} · 颜色越暖 Star 越高",
    xaxis_opts=opts.AxisOpts(type_="value", name="Stars"),
    yaxis_opts=opts.AxisOpts(type_="value", name="Forks"),
    visualmap_opts=opts.VisualMapOpts(
        min_=int(paired["pair_stars"].min()),
        max_=int(paired["pair_stars"].max()),
        dimension=0,
        is_calculable=True,
        orient="horizontal",
        pos_left="center",
        pos_bottom="0%",
        range_color=["#9ecbff", "#f0a23b", "#d94841"],
    ),
)
scatter.render(str(output / "stars_forks.html"))

grouped = table.dropna(subset=["stars"]).groupby("language").filter(lambda group: len(group) >= 5)
language_groups = list(grouped.groupby("language")["stars"])
box = Boxplot(init_opts=chart_options())
box.add_xaxis([name for name, _ in language_groups]).add_yaxis(
    "Stars", box.prepare_data([values.tolist() for _, values in language_groups]),
)
configure(
    box, "主要语言的 Star 分布", "仅显示有至少 5 个有效仓库的语言",
    datazoom_opts=[opts.DataZoomOpts(type_="inside")],
)
box.render(str(output / "star_boxplot.html"))

cloud = WordCloud(init_opts=chart_options())
cloud.add(
    "仓库数", stats["tag_counts"][:45], word_size_range=[14, 52], rotate_step=90,
    pos_top="21%", pos_bottom="5%", width="88%", height="71%",
)
configure(cloud, "仓库技术标签词云", f"按仓库计数 · {stats['repositories']} 个去重仓库")
cloud.render(str(output / "topic_words.html"))

clusters = Scatter(init_opts=chart_options())
clusters.add_xaxis([])
for label, group in table.dropna(subset=["cluster"]).groupby("cluster"):
    points = group[["stars", "days_since_update"]].to_numpy().tolist()
    clusters.add_yaxis(f"群组 {int(label)}", points, label_opts=opts.LabelOpts(is_show=False))
    clusters.options["series"][-1]["data"] = points
configure(
    clusters, "仓库热度与活跃度聚类", f"{stats['clustered_count']} 个有效仓库 · K-means，K=3",
    legend=opts.LegendOpts(pos_bottom="0%"),
    xaxis_opts=opts.AxisOpts(type_="log", min_=1, name="Stars"),
    yaxis_opts=opts.AxisOpts(type_="value", name="距更新天数"),
)
clusters.render(str(output / "clusters.html"))

timeline = Timeline(init_opts=chart_options())
recent = table.dropna(subset=["days_since_update", "stars"]).copy()
# 按当前快照中的更新时间区间分组，每个仓库只进入一个区间。
intervals = [(0, 7, "近 7 天"), (7, 30, "超过 7 天至 30 天"), (30, float("inf"), "超过 30 天")]
for low, high, label in intervals:
    subset = recent.loc[recent["days_since_update"].le(high)]
    if low:
        subset = subset.loc[subset["days_since_update"].gt(low)]
    best = subset.nlargest(5, "stars").iloc[::-1]
    bar = Bar().add_xaxis(best["repo_name"].tolist()).add_yaxis("Stars", best["stars"].tolist()).reversal_axis()
    configure(bar, "按近期更新时间查看 Star 排名", f"{label} · 区间内共 {len(subset)} 个仓库")
    timeline.add(bar, label)
timeline.add_schema(is_auto_play=True, is_loop_play=True, play_interval=2200)
timeline.render(str(output / "activity_timeline.html"))
