"""统一网页图表的尺寸和本地 JavaScript 路径。"""

from pyecharts import options as opts


def chart_options(height="450px"):
    return opts.InitOpts(width="100%", height=height, js_host="../static/")
