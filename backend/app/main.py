from __future__ import annotations

import ipaddress
import logging
import os
import re
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from urllib.parse import urlparse

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from .ai.generators import StudyContentGenerator
from .ai.rag import RAGEngine
from .config import settings
from .database import db
from .export.pptx_builder import build_notes_markdown, build_pptx_bytes
from .jobs import cleanup_uploaded_file, process_file_job, process_link_job
from .models import (
    AskQuestionRequest,
    ChatMessage,
    HealthResponse,
    IngestionJob,
    Lecture,
    RecommendedVideo,
    SearchResultResponse,
    UpdateSlidesRequest,
    UploadAcceptedResponse,
    UploadLinkRequest,
    UserProgress,
)
from .seed import seed_and_index
from .vector_store import vector_store

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
logger = logging.getLogger("learneasy.api")

ALLOWED_EXTENSIONS = {".pdf", ".mp3", ".wav", ".m4a", ".ogg", ".flac", ".mp4", ".webm", ".mov", ".txt", ".md", ".srt", ".vtt"}


def _safe_filename_slug(name: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", name).strip("_")
    return slug[:60] or "learneasy_export"


def _is_safe_public_url(url: str) -> bool:
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return False
    host = parsed.hostname.lower()
    if host in {"localhost", "127.0.0.1", "0.0.0.0", "::1"} or host.endswith(".local"):
        return False
    try:
        ip = ipaddress.ip_address(host)
        return not (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved)
    except ValueError:
        # Hostname, not literal IP — reject raw metadata domains
        if host == "metadata.google.internal":
            return False
        return True


@asynccontextmanager
async def lifespan(_: FastAPI):
    seed_and_index(force_demo=settings.seed_demo_lectures)
    logger.info(
        "LearnEasy API v%s started | mode=%s | lectures=%d | chunks=%d",
        settings.app_version,
        settings.ai_provider_mode(),
        len(db.get_all_lectures()),
        vector_store.total_indexed_chunks(),
    )
    yield


app = FastAPI(
    title="LearnEasy API",
    description="Production backend for lecture ingestion, interactive notes, PPT generation, cited AI Q&A, quizzes, and related videos.",
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.parsed_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(_: Request, exc: Exception):
    logger.exception("Unhandled API error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please try again."},
    )


# ---------------------------------------------------------------------------
# Health & Lectures
# ---------------------------------------------------------------------------
@app.get("/api/health", response_model=HealthResponse)
def health_check():
    return HealthResponse(
        status="healthy",
        app=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        ai_mode=settings.ai_provider_mode(),
        lecture_count=len(db.get_all_lectures()),
        indexed_chunks=vector_store.total_indexed_chunks(),
        timestamp=datetime.now().isoformat(),
    )


@app.get("/api/lectures", response_model=List[Lecture])
def list_lectures():
    return db.get_all_lectures()


@app.get("/api/lectures/{lecture_id}", response_model=Lecture)
def get_lecture(lecture_id: str):
    lecture = db.get_lecture(lecture_id)
    if not lecture:
        raise HTTPException(status_code=404, detail="Lecture not found")
    return lecture


@app.delete("/api/lectures/{lecture_id}")
def delete_lecture(lecture_id: str):
    lecture = db.get_lecture(lecture_id)
    if not lecture:
        raise HTTPException(status_code=404, detail="Lecture not found")
    cleanup_uploaded_file(lecture)
    db.delete_lecture(lecture_id)
    return {"success": True, "deletedId": lecture_id}


@app.patch("/api/lectures/{lecture_id}/slides", response_model=Lecture)
def update_presentation_slides(lecture_id: str, payload: UpdateSlidesRequest):
    lecture = db.get_lecture(lecture_id)
    if not lecture:
        raise HTTPException(status_code=404, detail="Lecture not found")
    # Renumber sequentially
    renumbered = [
        slide.model_copy(update={"slide_number": idx + 1})
        for idx, slide in enumerate(payload.slides)
    ]
    updated = lecture.model_copy(update={"presentation_slides": renumbered})
    db.save_lecture(updated)
    return updated


@app.get("/api/lectures/{lecture_id}/export/pptx")
def export_pptx(lecture_id: str, theme: str = Query("indigo", pattern="^(indigo|emerald|slate|academic)$")):
    lecture = db.get_lecture(lecture_id)
    if not lecture:
        raise HTTPException(status_code=404, detail="Lecture not found")
    pptx_bytes = build_pptx_bytes(lecture, theme=theme)
    filename = f"{_safe_filename_slug(lecture.title)}_LearnEasy.pptx"
    return Response(
        content=pptx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/lectures/{lecture_id}/export/notes")
def export_notes(lecture_id: str):
    lecture = db.get_lecture(lecture_id)
    if not lecture:
        raise HTTPException(status_code=404, detail="Lecture not found")
    md_content = build_notes_markdown(lecture)
    filename = f"{_safe_filename_slug(lecture.title)}_Notes.md"
    return Response(
        content=md_content,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ---------------------------------------------------------------------------
# Upload & Background Ingestion Jobs
# ---------------------------------------------------------------------------
@app.post("/api/upload/file", response_model=UploadAcceptedResponse)
async def upload_file(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    original_name = os.path.basename(file.filename or "lecture.bin")
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: PDF, MP3, WAV, M4A, MP4, WebM, MOV, TXT, MD, SRT, VTT.",
        )

    lecture_id = f"lec-{uuid.uuid4().hex[:8]}"
    job_id = f"job-{uuid.uuid4().hex[:8]}"
    saved_path = settings.resolved_upload_dir() / f"{lecture_id}{ext}"

    max_bytes = settings.max_upload_mb * 1024 * 1024
    written = 0
    try:
        with open(saved_path, "wb") as out:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                written += len(chunk)
                if written > max_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail=f"File exceeds maximum allowed size of {settings.max_upload_mb} MB.",
                    )
                out.write(chunk)
        if written == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    except HTTPException:
        if saved_path.exists():
            saved_path.unlink(missing_ok=True)
        raise
    finally:
        await file.close()

    now_iso = datetime.now().isoformat()
    db.save_job(
        IngestionJob(
            id=job_id,
            lecture_id=lecture_id,
            status="uploading",
            progress_percent=12,
            message="File received. Queuing background ingestion job...",
            created_at=now_iso,
            updated_at=now_iso,
        )
    )
    background_tasks.add_task(process_file_job, job_id, lecture_id, str(saved_path), original_name)

    return UploadAcceptedResponse(
        job_id=job_id,
        lecture_id=lecture_id,
        filename=original_name,
        message="File upload accepted. Processing started in background.",
    )


@app.post("/api/upload/link", response_model=UploadAcceptedResponse)
async def upload_link(payload: UploadLinkRequest, background_tasks: BackgroundTasks):
    url = payload.url.strip()
    if not _is_safe_public_url(url):
        raise HTTPException(
            status_code=400,
            detail="Please provide a valid public http:// or https:// lecture link.",
        )

    lecture_id = f"lec-{uuid.uuid4().hex[:8]}"
    job_id = f"job-{uuid.uuid4().hex[:8]}"
    now_iso = datetime.now().isoformat()

    db.save_job(
        IngestionJob(
            id=job_id,
            lecture_id=lecture_id,
            status="uploading",
            progress_percent=12,
            message="Link accepted. Queuing ingestion job...",
            created_at=now_iso,
            updated_at=now_iso,
        )
    )
    background_tasks.add_task(process_link_job, job_id, lecture_id, url)

    return UploadAcceptedResponse(
        job_id=job_id,
        lecture_id=lecture_id,
        url=url,
        message="URL accepted. Processing started in background.",
    )


@app.get("/api/jobs/{job_id}", response_model=IngestionJob)
def get_job_status(job_id: str):
    job = db.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@app.get("/api/uploads/{filename}")
def serve_upload(filename: str):
    safe_name = os.path.basename(filename)
    if safe_name != filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    upload_root = settings.resolved_upload_dir().resolve()
    target = (upload_root / safe_name).resolve()
    if upload_root not in target.parents or not target.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path=str(target))


# ---------------------------------------------------------------------------
# Search, RAG AI Assistant, Chat History, Progress, Similar Videos
# ---------------------------------------------------------------------------
@app.get("/api/lectures/{lecture_id}/search", response_model=SearchResultResponse)
def search_lecture(lecture_id: str, q: str = Query(..., min_length=1, max_length=300), top_k: int = Query(5, ge=1, le=20)):
    lecture = db.get_lecture(lecture_id)
    if not lecture:
        raise HTTPException(status_code=404, detail="Lecture not found")
    results = RAGEngine.retrieve(lecture_id, q, top_k=top_k)
    return SearchResultResponse(lecture_id=lecture_id, query=q, results=results)


@app.post("/api/rag/ask", response_model=ChatMessage)
def ask_question(payload: AskQuestionRequest):
    lecture = db.get_lecture(payload.lecture_id)
    if not lecture:
        raise HTTPException(status_code=404, detail="Lecture not found")

    user_msg = ChatMessage(
        id=f"usr-{uuid.uuid4().hex[:10]}",
        role="user",
        content=payload.question.strip(),
        timestamp=datetime.now().strftime("%I:%M %p"),
    )
    db.append_chat_message(lecture.id, user_msg)

    assistant_msg = RAGEngine.answer_question(lecture, payload.question.strip())
    db.append_chat_message(lecture.id, assistant_msg)
    return assistant_msg


@app.get("/api/lectures/{lecture_id}/chat", response_model=List[ChatMessage])
def get_chat_history(lecture_id: str):
    if not db.get_lecture(lecture_id):
        raise HTTPException(status_code=404, detail="Lecture not found")
    return db.get_chat_history(lecture_id)


@app.delete("/api/lectures/{lecture_id}/chat")
def clear_chat_history(lecture_id: str):
    if not db.get_lecture(lecture_id):
        raise HTTPException(status_code=404, detail="Lecture not found")
    db.clear_chat_history(lecture_id)
    return {"success": True}


@app.get("/api/lectures/{lecture_id}/progress", response_model=UserProgress)
def get_progress(lecture_id: str):
    if not db.get_lecture(lecture_id):
        raise HTTPException(status_code=404, detail="Lecture not found")
    return db.get_progress(lecture_id)


@app.put("/api/lectures/{lecture_id}/progress", response_model=UserProgress)
def save_progress(lecture_id: str, payload: UserProgress):
    if not db.get_lecture(lecture_id):
        raise HTTPException(status_code=404, detail="Lecture not found")
    return db.save_progress(lecture_id, payload)


@app.get("/api/videos/recommend", response_model=List[RecommendedVideo])
def recommend_videos(
    lecture_id: Optional[str] = Query(None),
    query: Optional[str] = Query(None),
):
    topic = (query or "").strip()
    if not topic and lecture_id:
        lecture = db.get_lecture(lecture_id)
        if lecture:
            return lecture.recommended_videos or StudyContentGenerator.curate_similar_videos(lecture.title)
    return StudyContentGenerator.curate_similar_videos(topic or "Computer Science Lecture")


# ---------------------------------------------------------------------------
# Production Static SPA Serving (single-container deployment)
# ---------------------------------------------------------------------------
_static_dir = Path(settings.static_dir)
if _static_dir.is_dir() and (_static_dir / "index.html").is_file():
    _assets_dir = _static_dir / "assets"
    if _assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(_assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API endpoint not found")
        candidate = (_static_dir / full_path).resolve()
        if _static_dir.resolve() in candidate.parents and candidate.is_file():
            return FileResponse(path=str(candidate))
        return FileResponse(path=str(_static_dir / "index.html"))
