from fastapi import FastAPI, WebSocket, Depends, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
import secrets
import os

from database import init_db, get_db
from ws_manager import connect, disconnect, broadcast

app = FastAPI()
security = HTTPBasic()

ADMIN_USER = "admin"
ADMIN_PASS = "admin123"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# -------- STATIC FILES (VERY IMPORTANT FIX) --------
app.mount(
    "/static",
    StaticFiles(directory=os.path.join(BASE_DIR, "../static")),
    name="static"
)

def verify_admin(credentials: HTTPBasicCredentials = Depends(security)):
    if not (
        secrets.compare_digest(credentials.username, ADMIN_USER)
        and secrets.compare_digest(credentials.password, ADMIN_PASS)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
            headers={"WWW-Authenticate": "Basic"},
        )

@app.on_event("startup")
def startup():
    init_db()

# -------- ROUTES --------

@app.get("/admin", response_class=FileResponse, dependencies=[Depends(verify_admin)])
def admin_page():
    return os.path.join(BASE_DIR, "../static/admin.html")

@app.get("/client", response_class=FileResponse)
def client_page():
    return os.path.join(BASE_DIR, "../static/client.html")

@app.websocket("/ws/{system_id}")
async def websocket(ws: WebSocket, system_id: str):
    await connect(ws, system_id)
    try:
        while True:
            data = await ws.receive_json()
            conn = get_db()
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO watch_log
                (system_id, video_id, video_title, watch_time, playback_mode)
                VALUES (?, ?, ?, ?, ?)
            """, (
                system_id,
                data["video_id"],
                data["video_title"],
                data["watch_time"],
                data["playback_mode"]
            ))
            conn.commit()
            conn.close()
    except:
        disconnect(system_id)

@app.post("/play", dependencies=[Depends(verify_admin)])
async def play_video(data: dict):
    url = data["url"]
    video_id = url.split("v=")[-1].split("/")[-1]
    await broadcast({"action": "PLAY", "video_id": video_id})
    return {"status": "playing"}

@app.post("/stop", dependencies=[Depends(verify_admin)])
async def stop_video():
    await broadcast({"action": "STOP"})
    return {"status": "stopped"}

@app.get("/report", dependencies=[Depends(verify_admin)])
def report_all():
    conn = get_db()
    cur = conn.cursor()
    rows = cur.execute("""
        SELECT system_id, video_title, playback_mode,
               COUNT(*), MAX(watch_time), MAX(last_seen)
        FROM watch_log
        GROUP BY system_id, video_id, playback_mode
        ORDER BY last_seen DESC
    """).fetchall()
    conn.close()

    return [{
        "system_id": r[0],
        "video_title": r[1],
        "playback_mode": r[2],
        "play_count": r[3],
        "watch_time": r[4],
        "last_seen": r[5]
    } for r in rows]

@app.get("/report/video-wise", dependencies=[Depends(verify_admin)])
def report_video_wise():
    conn = get_db()
    cur = conn.cursor()

    rows = cur.execute("""
        SELECT video_id, video_title, system_id, playback_mode,
               COUNT(*), MAX(watch_time), MAX(last_seen)
        FROM watch_log
        GROUP BY video_id, system_id, playback_mode
        ORDER BY video_title
    """).fetchall()

    conn.close()

    videos = {}
    for v_id, title, sys, mode, cnt, wt, last in rows:
        if v_id not in videos:
            videos[v_id] = {"video_title": title, "systems": []}
        videos[v_id]["systems"].append({
            "system_id": sys,
            "playback_mode": mode,
            "play_count": cnt,
            "watch_time": wt,
            "last_seen": last
        })

    return videos
@app.get("/")
def root():
    return {"status": "ok"}

