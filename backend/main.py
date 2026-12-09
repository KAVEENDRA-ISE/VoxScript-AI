from pathlib import Path
import asyncio, hashlib, secrets, time
from datetime import datetime, timezone

from urllib.parse import urlparse


from .database import engine, notes
from .services.speech import decode
from .services.translation import router as translation_router
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict

app = FastAPI()
app.include_router(translation_router)


@app.get("/api/health")
def health():
    with engine.connect() as conn:
        conn.exec_driver_sql("SELECT 1")
    return {"database": engine.dialect.name}


class Note(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=120)
    content: str = Field(min_length=1, max_length=100000)
    seconds: int = Field(default=0, ge=0, le=86400)


@app.middleware("http")
async def session(request: Request, call_next):
    key = request.cookies.get("vox") or secrets.token_urlsafe(32)
    request.state.owner = hashlib.sha256(key.encode()).hexdigest()
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    if (
        request.url.path == "/api/notes"
        and not request.cookies.get("vox")
        and request.headers.get("sec-fetch-site") not in ("cross-site", "same-site")
        and request.headers.get("sec-fetch-mode") != "navigate"
        and response.status_code < 400
    ):
        response.set_cookie(
            "vox",
            key,
            httponly=True,
            samesite="strict",
            secure=request.url.scheme == "https",
            max_age=31536000,
        )
    return response


@app.get("/api/history-status")
def history_status(request: Request):
    from sqlalchemy import func, select

    with engine.connect() as conn:
        count = conn.scalar(
            select(func.count())
            .select_from(notes)
            .where(notes.c.owner == request.state.owner)
        )
    return {
        "database": engine.dialect.name,
        "browser": (
            request.state.owner[:12] if request.cookies.get("vox") else "missing"
        ),
        "visible": count,
    }


@app.get("/api/notes")
def history(request: Request):
    query = (
        notes.select()
        .where(notes.c.owner == request.state.owner)
        .order_by(notes.c.created.desc())
    )
    with engine.connect() as conn:
        return [
            {k: v for k, v in row.items() if k != "owner"}
            for row in conn.execute(query).mappings()
        ]


@app.post("/api/notes", status_code=201)
def create(note: Note, request: Request):
    row = dict(
        id=secrets.token_hex(16),
        created=datetime.now(timezone.utc).isoformat(),
        **note.model_dump()
    )
    with engine.begin() as conn:
        conn.execute(notes.insert().values(owner=request.state.owner, **row))
    return row


@app.api_route("/api/notes/{uid}", methods=["DELETE", "PUT"])
def change(uid: str, request: Request, note: Note | None = None):
    if request.method == "PUT" and not note:
        raise HTTPException(422)
    op = (
        notes.delete()
        if request.method == "DELETE"
        else notes.update().values(**note.model_dump())
    )
    with engine.begin() as conn:
        if not conn.execute(
            op.where(notes.c.id == uid, notes.c.owner == request.state.owner)
        ).rowcount:
            raise HTTPException(404)
    return {"ok": True}


lock = asyncio.Lock()


@app.websocket("/live")
async def live(ws: WebSocket):
    if urlparse(ws.headers.get("origin", "")).netloc != ws.headers.get("host"):
        return await ws.close(code=1008)
    await ws.accept()
    lang = ws.query_params.get("lang")
    if lang not in ("en", "hi", "kn", "mix"):
        lang = None
    buf = bytearray()
    last = 0
    start = time.monotonic()
    try:
        while time.monotonic() - start < 630:
            event = await asyncio.wait_for(ws.receive(), 60)
            if event["type"] == "websocket.disconnect":
                return
            done = event.get("text") == "stop"
            data = event.get("bytes", b"")
            if len(data) > 32000 or len(data) % 2:
                return await ws.close(code=1008)
            buf.extend(data)
            # Keep a bilingual phrase together across short pauses.
            final = done or len(buf) >= 32000 * 24
            if final or len(buf) - last >= 32000 * max(3, len(buf) // (32000 * 4)):
                async with lock:
                    result = await asyncio.to_thread(decode, bytes(buf), lang, final)
                if result is None:
                    await ws.send_json(
                        {
                            "error": "Repeated or damaged text detected twice. Review the draft before saving."
                        }
                    )
                    return await ws.close()
                await ws.send_json(dict(text=result, final=final, done=done))
                last = len(buf)
                if final:
                    buf.clear()
                    last = 0
                if done:
                    return await ws.close()
        await ws.close(code=1008)
    except WebSocketDisconnect:
        pass
    except Exception:
        import logging

        logging.exception("Transcription failed")
        await ws.close(code=1011)


app.mount(
    "/",
    StaticFiles(
        directory=Path(__file__).resolve().parents[1] / "frontend" / "dist", html=True
    ),
)
