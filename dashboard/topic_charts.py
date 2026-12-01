"""将主题覆盖与主题重叠统计渲染为 Pyecharts 图表。"""

import argparse
from pathlib import Path

import pandas as pd
from pyecharts import options as opts
from pyecharts.charts import Bar, HeatMap
from chart_assets import chart_options

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--subtitle", default="")
subtitle = parser.parse_args().subtitle

names = {
    "artificial-intelligence": "人工智能",
    "llm": "大语言模型",
    "machine-learning": "机器学习",
    "deep-learning": "深度学习",
    "computer-vision": "计算机视觉",
    "natural-language-processing": "自然语言",
    "generative-ai": "生成式 AI",
    "ai-agents": "AI Agent",
    "speech-recognition": "语音识别",
}
counts = pd.read_csv("data/processed/topic_counts.csv", encoding="utf-8-sig")
matrix = pd.read_csv("data/processed/topic_overlap.csv", index_col="topic_slug", encoding="utf-8-sig")
topics = counts["topic_slug"].tolist()
labels = [names.get(topic, topic) for topic in topics]

coverage = (
    Bar(init_opts=chart_options())
    .add_xaxis(labels[::-1])
    .add_yaxis("仅此主题", counts["exclusive_count"].tolist()[::-1], stack="coverage")
    .add_yaxis("也出现于其他主题", counts["shared_count"].tolist()[::-1], stack="coverage")
    .reversal_axis()
    .set_colors(["#577fcb", "#107d89"])
    .set_series_opts(label_opts=opts.LabelOpts(is_show=False))
    .set_global_opts(
        title_opts=opts.TitleOpts(title="技术方向样本覆盖", subtitle=subtitle),
        legend_opts=opts.LegendOpts(pos_bottom="1%"),
        tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="shadow"),
        xaxis_opts=opts.AxisOpts(min_interval=1),
    )
)

cells = [
    [x, y, int(matrix.loc[row, column])]
    for y, row in enumerate(topics)
    for x, column in enumerate(topics)
]
overlap = (
    HeatMap(init_opts=chart_options())
    .add_xaxis(labels)
    .add_yaxis("共同仓库数", labels, cells, label_opts=opts.LabelOpts(is_show=False))
    .set_global_opts(
        title_opts=opts.TitleOpts(title="技术方向重叠", subtitle="对角线为各主题内的仓库数"),
        legend_opts=opts.LegendOpts(is_show=False),
        xaxis_opts=opts.AxisOpts(axislabel_opts=opts.LabelOpts(rotate=25, interval=0)),
        yaxis_opts=opts.AxisOpts(is_inverse=True),
        visualmap_opts=opts.VisualMapOpts(
            max_=int(counts["repo_count"].max()),
            range_color=["#f1f6ff", "#81acd7", "#224d97"],
            orient="horizontal", pos_bottom="0%", pos_left="center",
        ),
        tooltip_opts=opts.TooltipOpts(trigger="item"),
    )
)
overlap.options["grid"] = {"left": "16%", "right": "9%", "top": 73, "bottom": 105}

output = Path("dashboard/generated")
output.mkdir(parents=True, exist_ok=True)
coverage.render(str(output / "topic_coverage.html"))
overlap.render(str(output / "topic_overlap.html"))
print("已生成主题覆盖与重叠图")
