from pathlib import Path

from fastapi import FastAPI, WebSocket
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
