from __future__ import annotations

import asyncio
import logging
import os
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from .ai.generators import StudyContentGenerator
from .ai.llm import LLMClient
from .config import settings
from .database import db
from .ingestion.chunker import LectureChunker
from .ingestion.parser import LectureParser
from .models import IngestionJob, Lecture, TranscriptSegment

logger = logging.getLogger(__name__)

TEXT_EXTENSIONS = {".txt", ".md", ".srt", ".vtt"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".ogg", ".flac"}


def _now_iso() -> str:
    return datetime.now().isoformat()


def _update_job(job: IngestionJob, status: str, percent: int, message: str, error: str | None = None) -> None:
    job.status = status  # type: ignore[assignment]
    job.progress_percent = percent
    job.message = message
    job.error = error
    job.updated_at = _now_iso()
    db.save_job(job)


def _human_size(path: Path) -> str:
    if not path.exists():
        return "0.0 MB"
    size_bytes = path.stat().st_size
    if size_bytes < 1024 * 1024:
        return f"{max(1, round(size_bytes / 1024))} KB"
    return f"{size_bytes / (1024 * 1024):.1f} MB"


async def process_file_job(job_id: str, lecture_id: str, saved_path: str, original_filename: str) -> None:
    job = db.get_job(job_id)
    if not job:
        return

    path = Path(saved_path)
    ext = path.suffix.lower()
    is_pdf = ext == ".pdf"
    is_text = ext in TEXT_EXTENSIONS
    is_audio = ext in AUDIO_EXTENSIONS
    lec_type = "pdf" if is_pdf else ("audio" if is_audio or is_text else "video")

    try:
        _update_job(
            job,
            "parsing",
            25,
            "Extracting text & layout from PDF slides..."
            if is_pdf
            else ("Parsing transcript & timestamps..." if is_text else "Analyzing media file & extracting audio..."),
        )
        await asyncio.sleep(0.25)

        clean_title = os.path.splitext(original_filename)[0].replace("_", " ").replace("-", " ").strip()
        title = clean_title[:1].upper() + clean_title[1:] if clean_title else "Uploaded Lecture"

        slides = None
        transcript = None
        page_count = None
        duration = None
        media_url = None

        if is_pdf:
            slides, page_count = await asyncio.to_thread(LectureParser.parse_pdf, path)
            if not slides:
                raise ValueError("The uploaded PDF contains no readable pages.")
            chunks = LectureChunker.chunk_slides(lecture_id, slides)
            media_url = f"/api/uploads/{path.name}"
        elif is_text:
            transcript, duration = await asyncio.to_thread(LectureParser.parse_subtitle_or_text, path)
            chunks = LectureChunker.chunk_transcript(lecture_id, transcript, lec_type)
        else:
            media_url = f"/api/uploads/{path.name}"
            whisper_result = await asyncio.to_thread(LLMClient.transcribe_audio_openai, path)
            if whisper_result and whisper_result.get("segments"):
                transcript = [
                    TranscriptSegment(
                        id=f"seg-{idx + 1}",
                        start_time=float(seg.get("start", idx * 30.0)),
                        end_time=float(seg.get("end", (idx + 1) * 30.0)),
                        speaker="Lecturer",
                        text=str(seg.get("text", "")).strip(),
                    )
                    for idx, seg in enumerate(whisper_result["segments"])
                    if str(seg.get("text", "")).strip()
                ]
                duration = float(whisper_result.get("duration") or (transcript[-1].end_time if transcript else 600.0))
            else:
                duration = 540.0
                source_note = (
                    "Note: configure OPENAI_API_KEY in .env for automatic Whisper speech-to-text transcription."
                )
                transcript = LectureParser.build_media_transcript_placeholder(title, duration, source_note=source_note)
            chunks = LectureChunker.chunk_transcript(lecture_id, transcript, lec_type)

        _update_job(job, "chunking", 55, "Chunking content with timestamp & slide metadata...")
        await asyncio.sleep(0.2)

        _update_job(job, "vector_indexing", 78, "Generating vector embeddings, PPT deck, notes & quiz...")
        notes, ppt_slides, quiz, videos = await asyncio.to_thread(
            StudyContentGenerator.generate_all, title, chunks, is_pdf
        )

        course_code = "PDF-LEC" if is_pdf else ("TXT-LEC" if is_text else ("AUD-LEC" if is_audio else "VID-LEC"))
        lecture = Lecture(
            id=lecture_id,
            title=title,
            course_code=course_code,
            instructor="Uploaded Source",
            type=lec_type,  # type: ignore[arg-type]
            media_url=media_url,
            duration=duration,
            page_count=page_count,
            created_at=_now_iso(),
            file_size=_human_size(path),
            status="ready",
            is_demo=False,
            transcript=transcript,
            slides=slides,
            chunks=chunks,
            notes=notes,
            presentation_slides=ppt_slides,
            recommended_videos=videos,
            quiz=quiz,
        )

        db.save_lecture(lecture)
        _update_job(job, "ready", 100, "Done! Lecture notes, PPT deck, AI Assistant & quiz are ready.")
        logger.info("Processed file lecture %s (%s) with %d chunks", lecture_id, original_filename, len(chunks))

    except Exception as exc:
        logger.exception("Failed processing file job %s", job_id)
        if path.exists():
            try:
                path.unlink()
            except OSError:
                pass
        _update_job(job, "error", 0, f"Processing failed: {exc}", error=str(exc))


async def process_link_job(job_id: str, lecture_id: str, url: str) -> None:
    job = db.get_job(job_id)
    if not job:
        return

    try:
        parsed = urlparse(url)
        is_youtube = "youtube.com" in parsed.netloc.lower() or "youtu.be" in parsed.netloc.lower()

        _update_job(job, "parsing", 25, "Fetching lecture metadata & captions...")
        title, author = await LectureParser.fetch_url_metadata(url)

        transcript: list[TranscriptSegment] = []
        duration = 720.0
        if is_youtube:
            _update_job(job, "transcribing", 40, "Extracting timestamped YouTube transcript...")
            transcript, yt_duration = await asyncio.to_thread(LectureParser.fetch_youtube_transcript, url)
            if transcript:
                duration = yt_duration

        if not transcript:
            transcript = LectureParser.build_media_transcript_placeholder(
                title,
                duration=duration,
                source_note="Captions were unavailable for this URL.",
            )

        _update_job(job, "chunking", 58, "Segmenting lecture transcript & preserving timestamps...")
        chunks = LectureChunker.chunk_transcript(lecture_id, transcript, "video")
        await asyncio.sleep(0.15)

        _update_job(job, "vector_indexing", 82, "Synthesizing study notes, PPT slides & quiz...")
        notes, ppt_slides, quiz, videos = await asyncio.to_thread(
            StudyContentGenerator.generate_all, title, chunks, False
        )

        lecture = Lecture(
            id=lecture_id,
            title=title,
            course_code="YT-LEC" if is_youtube else "WEB-LEC",
            instructor=author or "Web Instructor",
            type="video",
            media_url=None,
            source_url=url,
            duration=duration,
            created_at=_now_iso(),
            file_size="Streaming URL",
            status="ready",
            is_demo=False,
            transcript=transcript,
            chunks=chunks,
            notes=notes,
            presentation_slides=ppt_slides,
            recommended_videos=videos,
            quiz=quiz,
        )

        db.save_lecture(lecture)
        _update_job(job, "ready", 100, "Done! Lecture notes, PPT deck, AI Assistant & quiz are ready.")
        logger.info("Processed link lecture %s (%s)", lecture_id, url)

    except Exception as exc:
        logger.exception("Failed processing link job %s", job_id)
        _update_job(job, "error", 0, f"Link ingestion failed: {exc}", error=str(exc))


def cleanup_uploaded_file(lecture: Lecture) -> None:
    if lecture.media_url and lecture.media_url.startswith("/api/uploads/"):
        filename = os.path.basename(lecture.media_url)
        target = settings.resolved_upload_dir() / filename
        if target.exists() and target.is_file():
            try:
                target.unlink()
            except OSError:
                pass
