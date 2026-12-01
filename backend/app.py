import asyncio
import csv
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

dashboard = Path(__file__).resolve().parents[1] / "dashboard"
app = FastAPI(title="AI GitHub Analytics")

# 概览页通过 /generated/ 加载两张已生成的图表。
app.mount("/generated", StaticFiles(directory=dashboard / "generated"), name="charts")


@app.get("/", include_in_schema=False)
def overview():
    return FileResponse(dashboard / "overview.html")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.websocket("/ws/test")
async def websocket_test(websocket: WebSocket):
    await websocket.accept()
    await websocket.send_text("WebSocket connection OK")
    await websocket.close()


@app.websocket("/ws/replay")
async def replay_stars(websocket: WebSocket):
    await websocket.accept()
    ranking = dashboard.parent / "data" / "processed" / "star_top5.csv"

    try:
        if not ranking.is_file():
            await websocket.send_text("找不到排名 CSV，请先运行 run_demo.py。")
        else:
            with ranking.open(encoding="utf-8-sig", newline="") as file:
                rows = list(csv.DictReader(file))

            # 按 CSV 中的名次顺序逐条推送。
            for row in rows:
                await websocket.send_text(
                    f"第 {row['rank']} 名：{row['repo_name']} · {row['stars']} Stars"
                )
                await asyncio.sleep(1)

            await websocket.send_text(f"离线样本回放完成，共 {len(rows)} 条。")

        await websocket.close()
    except WebSocketDisconnect:
        return
