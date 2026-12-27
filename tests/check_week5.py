r"""第五周联调检查：先启动 start_demo.cmd，再运行本脚本。

示例：
    .\.venv\Scripts\python.exe tests\check_week5.py
"""

import asyncio
import json
import os

import requests
import websockets

BASE = os.environ.get("BASE", "http://127.0.0.1:8000").rstrip("/")
WS = BASE.replace("http://", "ws://").replace("https://", "wss://") + "/ws/replay"


def check(label, condition, detail=""):
    if not condition:
        raise AssertionError(f"{label}: {detail}")
    print(f"PASS {label}")


def main():
    health = requests.get(f"{BASE}/api/health", timeout=10)
    check("健康检查", health.status_code == 200 and health.json() == {"status": "ok"})

    for path in ("/", "/trends", "/monitor", "/generated/stars_forks.html", "/generated/activity_timeline.html"):
        response = requests.get(BASE + path, timeout=20)
        check(f"页面 {path}", response.status_code == 200)

    kpis = requests.get(f"{BASE}/api/kpis", timeout=20).json()
    check(
        "KPI 口径",
        kpis == {
            "repositories": 2000,
            "active_30_days": 912,
            "created_count": 8,
            "python": 961,
            "python_share": 48.05,
            "python_llm": 151,
            "paired": 1000,
        },
        json.dumps(kpis, ensure_ascii=False),
    )

    rows = requests.get(f"{BASE}/api/repositories", timeout=30).json()
    python_rows = [row for row in rows if (row.get("language") or "").casefold() == "python"]
    python_llm = [
        row for row in python_rows
        if "llm" in {topic.casefold() for topic in (row.get("sample_topics") or "").split("|") if topic}
    ]
    check("仓库总数", len(rows) == 2000, str(len(rows)))
    check("Python 筛选", len(python_rows) == 961, str(len(python_rows)))
    check("Python + llm 筛选", len(python_llm) == 151, str(len(python_llm)))

    comparison = requests.get(f"{BASE}/api/comparison", timeout=20).json()
    check("两期匹配 1000", comparison.get("matched") == 1000, str(comparison.get("matched")))
    check("两期 Star 可比 1000", comparison.get("stars_comparable") == 1000, str(comparison.get("stars_comparable")))
    check(
        "最大增幅为 orca 912",
        comparison["top_star_gains"][0] == {
            "repository": "stablyai/orca",
            "baseline": 159572,
            "followup": 160484,
            "change": 912,
        },
        str(comparison["top_star_gains"][:1]),
    )

    scatter = requests.get(f"{BASE}/generated/stars_forks.html", timeout=20).text
    timeline = requests.get(f"{BASE}/generated/activity_timeline.html", timeout=20).text
    check("散点图含视觉映射", '"visualMap"' in scatter)
    check("时间轴自动轮播", '"autoPlay": true' in timeline)

    async def check_websocket():
        async with websockets.connect(WS) as websocket:
            messages = [json.loads(await websocket.recv()) for _ in range(6)]
        check("WebSocket 五条 ranking", [m["type"] for m in messages[:5]] == ["ranking"] * 5)
        check("WebSocket 完成信号", messages[-1] == {"type": "complete", "count": 5}, str(messages[-1]))

    asyncio.run(check_websocket())
    print("ALL PASS")


if __name__ == "__main__":
    main()
