import asyncio
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .live_data import (
    DEFAULT_TOPIC,
    REFRESH_SECONDS,
    LiveDataError,
    fetch_live_snapshot,
    normalize_topic,
)
from .stream_analysis import StreamAnalysis

dashboard = Path(__file__).resolve().parents[1] / "dashboard"
processed = dashboard.parent / "data" / "processed"
app = FastAPI(title="AI GitHub Analytics")

# 概览页通过 /generated/ 加载两张已生成的图表。
app.mount("/generated", StaticFiles(directory=dashboard / "generated"), name="charts")
app.mount("/static", StaticFiles(directory=dashboard / "static"), name="static")


@app.get("/", include_in_schema=False)
def overview():
    return FileResponse(dashboard / "overview.html")


@app.get("/trends", include_in_schema=False)
def trends():
    return FileResponse(dashboard / "trends.html")


@app.get("/monitor", include_in_schema=False)
def monitor():
    return FileResponse(dashboard / "monitor.html")


@app.get("/live", include_in_schema=False)
def live_page():
    return FileResponse(dashboard / "live.html")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/live")
def live_summary(topic: str = "", force: bool = False):
    try:
        return fetch_live_snapshot(topic or DEFAULT_TOPIC, force=force)
    except LiveDataError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@app.get("/api/study")
def study_summary():
    summary = processed / "study_summary.json"
    if not summary.is_file():
        raise HTTPException(status_code=404, detail="请先运行演示入口")
    return FileResponse(summary, media_type="application/json")


@app.get("/api/kpis")
def overview_kpis():
    summary_file = processed / "study_summary.json"
    source = processed / "study_repositories.csv"
    if not summary_file.is_file() or not source.is_file():
        raise HTTPException(status_code=404, detail="请先运行演示入口")

    summary = json.loads(summary_file.read_text(encoding="utf-8"))
    python_count = 0
    python_llm_count = 0
    repositories = 0
    with source.open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            repositories += 1
            language = (row.get("language") or "").casefold()
            topics = {topic.casefold() for topic in (row.get("sample_topics") or "").split("|") if topic}
            if language == "python":
                python_count += 1
                if "llm" in topics:
                    python_llm_count += 1

    paired = None
    comparison = processed / "snapshot_comparison.csv"
    if comparison.is_file():
        with comparison.open(encoding="utf-8-sig", newline="") as file:
            paired = sum(row.get("match_status") == "both" for row in csv.DictReader(file))

    return {
        "repositories": repositories,
        "active_30_days": summary.get("active_30_days"),
        "created_count": summary.get("created_count"),
        "python": python_count,
        "python_share": round(python_count / repositories * 100, 2) if repositories else 0,
        "python_llm": python_llm_count,
        "paired": paired,
    }


@app.get("/api/repositories")
def study_repositories():
    source = processed / "study_repositories.csv"
    if not source.is_file():
        raise HTTPException(status_code=404, detail="请先运行演示入口")
    fields = ("repo_name", "language", "repo_url", "stars", "updated_at", "sample_topics")
    with source.open(encoding="utf-8-sig", newline="") as file:
        return [
            {field: row.get(field, "") for field in fields}
            for row in csv.DictReader(file)
        ]


@app.get("/api/comparison")
def comparison_summary():
    comparison = processed / "snapshot_comparison.csv"
    if not comparison.is_file():
        return {"available": False}
    with comparison.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    matched = [row for row in rows if row["match_status"] == "both"]
    star_rows = [row for row in matched if row["stars_delta"]]
    largest_gains = sorted(star_rows, key=lambda row: int(row["stars_delta"]), reverse=True)
    return {
        "available": True,
        "matched": len(matched),
        "baseline_only": sum(row["match_status"] == "left_only" for row in rows),
        "followup_only": sum(row["match_status"] == "right_only" for row in rows),
        "stars_comparable": len(star_rows),
        "forks_comparable": sum(bool(row["forks_delta"]) for row in matched),
        "top_star_gains": [
            {
                "repository": row["repo_key"].removeprefix("https://github.com/"),
                "baseline": int(row["stars_t1"]),
                "followup": int(row["stars_t2"]),
                "change": int(row["stars_delta"]),
            }
            for row in largest_gains if int(row["stars_delta"]) > 0
        ][:5],
    }


@app.websocket("/ws/test")
async def websocket_test(websocket: WebSocket):
    await websocket.accept()
    await websocket.send_text("WebSocket connection OK")
    await websocket.close()


@app.websocket("/ws/live")
async def websocket_live(websocket: WebSocket):
    await websocket.accept()
    raw_topic = websocket.query_params.get("topic") or DEFAULT_TOPIC
    force_first = (websocket.query_params.get("force") or "").lower() in {"1", "true", "yes"}
    try:
        topic = normalize_topic(raw_topic)
    except LiveDataError as error:
        await websocket.send_json({
            "type": "error",
            "message": str(error),
            "topic": raw_topic,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        })
        await websocket.close(code=1008)
        return

    await websocket.send_json({
        "type": "status",
        "state": "connecting",
        "topic": topic,
        "interval_seconds": REFRESH_SECONDS,
    })
    first = True
    try:
        while True:
            try:
                snapshot = await asyncio.to_thread(
                    fetch_live_snapshot, topic, force=(first and force_first)
                )
                await websocket.send_json(snapshot)
            except LiveDataError as error:
                await websocket.send_json({
                    "type": "error",
                    "message": str(error),
                    "topic": topic,
                    "fetched_at": datetime.now(timezone.utc).isoformat(),
                })
            first = False
            await asyncio.sleep(REFRESH_SECONDS)
    except WebSocketDisconnect:
        return


@app.websocket("/ws/replay")
async def replay_stars(websocket: WebSocket):
    await websocket.accept()
    ranking = processed / "star_top5.csv"

    try:
        try:
            with ranking.open(encoding="utf-8-sig", newline="") as file:
                rows = [
                    {
                        "rank": int(row["rank"]),
                        "repo_name": row["repo_name"],
                        "repo_url": row["repo_url"],
                        "stars": int(row["stars"]),
                    }
                    for row in csv.DictReader(file)
                ]
        except FileNotFoundError:
            await websocket.send_json({
                "type": "error",
                "message": "找不到排名 CSV，请先运行 run_demo.py 生成演示数据。",
            })
            await websocket.close()
            return
        except (OSError, KeyError, TypeError, ValueError, csv.Error):
            await websocket.send_json({
                "type": "error",
                "message": "无法读取排名 CSV，请重新生成演示数据。",
            })
            await websocket.close()
            return

        forks = {}
        study = processed / "study_repositories.csv"
        if study.is_file():
            with study.open(encoding="utf-8-sig", newline="") as file:
                forks = {
                    row["repo_url"].casefold(): int(float(row["forks"]))
                    for row in csv.DictReader(file)
                    if row.get("forks")
                }
        analysis = StreamAnalysis()
        # 分开传递排名和完成状态，页面可以保留已经收到的记录。
        for index, row in enumerate(rows, start=1):
            await websocket.send_json({
                "type": "ranking", **row,
                "forks": forks.get(row["repo_url"].casefold()),
                "stats": analysis.record(row["stars"]),
            })
            if index < len(rows):
                await asyncio.sleep(1)

        await websocket.send_json({"type": "complete", "count": len(rows)})
        await websocket.close()
    except WebSocketDisconnect:
        return
