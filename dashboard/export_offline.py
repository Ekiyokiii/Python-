"""将本地样式、ECharts、Python 生成的配置和精简数据装进一个 HTML。"""
import json
from pathlib import Path
import re

from backend import views
from backend.stream_analysis import StreamAnalysis


def replay(mode, root):
    series = views.replay_rows(mode, root)
    window = StreamAnalysis()
    step = 0.25 if mode == "sample" else 1
    # 纯文件演示按固定的回放时钟预计算，不声称测量了网络吞吐量。
    return [{"type": "ranking", **row, "total": len(series),
             "stats": window.record(row["stars"], now=step * i)}
            for i, row in enumerate(series)]


def inline_json(data):
    # 抓取到的文字不能结束页面的 JSON 元素。
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")


def export(root=views.ROOT, out=None):
    static = views.ROOT / "dashboard/static"
    html = (views.ROOT / "dashboard/overview.html").read_text(encoding="utf-8")
    data = {"study": views.study(root), "repositories": views.repositories(root),
            "comparison": views.comparison(root), "charts": views.charts(root),
            "streams": {mode: replay(mode, root) for mode in ("ranking", "sample")}}
    scripts = ["echarts.min.js", "echarts-wordcloud.min.js", "charts.js",
               "repository_filter.js", "dashboard.js", "monitor.js"]
    for name in scripts:
        code = (static / name).read_text(encoding="utf-8")
        code = re.sub(r"</script", r"<\\/script", code, flags=re.I)
        marker = f'<script src="/static/{name}"></script>'
        if marker not in html:
            raise ValueError(f"模板缺少 {name}")
        html = html.replace(marker, "<script>" + code + "</script>")
    css = (static / "pages.css").read_text(encoding="utf-8")
    html = html.replace('<link rel="stylesheet" href="/static/pages.css">', f"<style>{css}</style>")
    html = html.replace("<!--OFFLINE-->", '<script type="application/json" id="offline-data">'
                        + inline_json(data) + "</script>")
    credits = [p.read_text(encoding="utf-8") for p in
               (static / "THIRD_PARTY.txt", static / "ECHARTS-NOTICE.txt", static / "ECHARTS-LICENSE.txt")]
    # ECharts 的图片导出代码中也有 </body> 字样，只能在主页面末尾插入声明。
    head, close, tail = html.rpartition("</body>")
    if not close:
        raise ValueError("页面模板没有结束标记")
    html = (head + '<script type="application/json" id="credits">'
            + inline_json(credits) + "</script>\n" + close + tail)
    (Path(out) if out else root / "Open.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    export()
