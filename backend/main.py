"""Local API for redactedMotion. The Svelte app talks only to this."""

from __future__ import annotations

import os
import re
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend import beats
from backend.engine_info import status
from backend.gallery import CARDS
from backend.jobs import STORE, library, resolve_rel, send_to_mosh
from backend.llm_scene import llm_ready, match_template, write_scene
from backend.paths import motion_dir, repo_root

app = FastAPI(title="redactedMotion")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class FilmIn(BaseModel):
    aspect: str = "16:9"
    quality: str = "1080p"
    fps: int = 24
    duration: float = 5
    format: str = "mp4"
    alpha: bool = False
    sync: str = "off"
    quick: bool = False


class RenderIn(BaseModel):
    scene: str
    params: dict = Field(default_factory=dict)
    film: FilmIn = Field(default_factory=FilmIn)
    beats: list[float] = Field(default_factory=list)
    code: str | None = None
    prompt: str | None = None
    audio_rel: str | None = None


class DescribeIn(BaseModel):
    prompt: str
    duration: float = 5


class LensIn(BaseModel):
    source: str
    cut: str = "half"
    beats: list[float] = Field(default_factory=list)
    film: FilmIn = Field(default_factory=FilmIn)


class ExportIn(BaseModel):
    source: str
    film: FilmIn = Field(default_factory=FilmIn)


class SendIn(BaseModel):
    rel: str


@app.get("/api/health")
def health():
    return status()


@app.get("/api/gallery")
def gallery():
    return {"cards": CARDS}


@app.get("/api/library")
def library_list():
    return {"items": library()}


@app.get("/api/library/{rel:path}")
def library_file(rel: str):
    try:
        path = resolve_rel(rel)
    except FileNotFoundError as exc:
        raise HTTPException(404, "That file is not in the motion folder.") from exc
    media = "application/octet-stream"
    if path.suffix == ".mp4":
        media = "video/mp4"
    elif path.suffix == ".webm":
        media = "video/webm"
    elif path.suffix == ".gif":
        media = "image/gif"
    elif path.suffix == ".png":
        media = "image/png"
    elif path.suffix == ".mov":
        media = "video/quicktime"
    return FileResponse(path, media_type=media, filename=path.name)


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str):
    try:
        return STORE.snapshot(job_id)
    except KeyError as exc:
        raise HTTPException(404, "No such render.") from exc


@app.post("/api/upload")
async def upload(file: UploadFile = File(...)):
    raw_name = Path(file.filename or "upload.bin").name
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", raw_name)[:80] or "upload.bin"
    folder = motion_dir() / "inbox" / uuid.uuid4().hex[:8]
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / safe
    data = await file.read()
    if len(data) > 250_000_000:
        raise HTTPException(413, "That file is over 250 MB.")
    dest.write_bytes(data)
    rel = str(dest.relative_to(motion_dir().resolve()))
    return {"rel": rel, "name": safe}


@app.post("/api/beats")
async def read_beats(file: UploadFile = File(...)):
    saved = await upload(file)
    path = resolve_rel(saved["rel"])
    try:
        found = beats.detect(path)
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc
    found["rel"] = saved["rel"]
    return found


@app.post("/api/describe")
def describe(body: DescribeIn):
    prompt = body.prompt.strip()
    if not prompt:
        raise HTTPException(400, "Write a sentence first.")
    if llm_ready():
        try:
            plan = write_scene(prompt, body.duration)
            plan["prompt"] = prompt
            return plan
        except Exception as exc:
            plan = match_template(prompt)
            plan["note"] = f"The model did not return a usable scene ({exc}). {plan['note']}"
            plan["prompt"] = prompt
            return plan
    plan = match_template(prompt)
    plan["prompt"] = prompt
    return plan


@app.post("/api/render")
def render(body: RenderIn):
    if body.scene == "custom" and not body.code:
        raise HTTPException(400, "Nothing to render.")
    payload = body.model_dump()
    return STORE.submit("scene", payload)


@app.post("/api/lens")
def lens(body: LensIn):
    if not body.source:
        raise HTTPException(400, "Pick a film first.")
    try:
        resolve_rel(body.source)
    except FileNotFoundError as exc:
        raise HTTPException(404, "That film is not in the motion folder.") from exc
    return STORE.submit("lens", body.model_dump())


@app.post("/api/export")
def export(body: ExportIn):
    try:
        resolve_rel(body.source)
    except FileNotFoundError as exc:
        raise HTTPException(404, "That film is not in the motion folder.") from exc
    return STORE.submit("export", body.model_dump())


@app.post("/api/send")
def send(body: SendIn):
    try:
        return send_to_mosh(body.rel)
    except FileNotFoundError as exc:
        raise HTTPException(404, "That file is gone.") from exc


def _mount_ui() -> None:
    if os.environ.get("MOTION_STATIC") != "1":
        return
    dist = repo_root() / "frontend" / "dist"
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True), name="ui")


_mount_ui()
