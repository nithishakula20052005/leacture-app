from __future__ import annotations

import logging
import os
import re
from pathlib import Path
from typing import List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

import httpx
from pypdf import PdfReader
from youtube_transcript_api import YouTubeTranscriptApi

from ..models import SlidePage, TranscriptSegment

logger = logging.getLogger(__name__)

SLIDE_COLORS = [
    "#1e1b4b",
    "#312e81",
    "#3730a3",
    "#1e3a5f",
    "#134e4a",
    "#3b0764",
    "#172554",
]

CAPTION_NOISE_RE = re.compile(r"\[(?:music|applause|laughter|clears throat|inaudible|silence)\]", re.IGNORECASE)
FILLER_RE = re.compile(r"\b(?:uh+|um+)\b", re.IGNORECASE)


def _clean_caption_text(text: str) -> str:
    cleaned = CAPTION_NOISE_RE.sub(" ", text)
    cleaned = FILLER_RE.sub(" ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _parse_timestamp_to_seconds(ts: str) -> float:
    ts = ts.strip().replace(",", ".")
    parts = ts.split(":")
    try:
        if len(parts) == 3:
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
        if len(parts) == 2:
            return int(parts[0]) * 60 + float(parts[1])
        return float(parts[0])
    except ValueError:
        return 0.0


def extract_youtube_video_id(url: str) -> Optional[str]:
    parsed = urlparse(url.strip())
    host = parsed.netloc.lower()
    if "youtu.be" in host:
        vid = parsed.path.strip("/").split("/")[0]
        return vid or None
    if "youtube.com" in host or "youtube-nocookie.com" in host:
        qs = parse_qs(parsed.query)
        if "v" in qs and qs["v"]:
            return qs["v"][0]
        parts = [p for p in parsed.path.split("/") if p]
        for prefix in ("live", "embed", "shorts", "v"):
            if prefix in parts:
                idx = parts.index(prefix)
                if idx + 1 < len(parts):
                    return parts[idx + 1]
    return None


class LectureParser:
    """Extracts structured slides or timestamped transcript segments from uploaded files and URLs."""

    @staticmethod
    def parse_pdf(file_path: Path) -> Tuple[List[SlidePage], int]:
        reader = PdfReader(str(file_path))
        total_pages = len(reader.pages)
        slides: List[SlidePage] = []

        for idx, page in enumerate(reader.pages):
            page_num = idx + 1
            raw_text = (page.extract_text() or "").strip()
            lines = [re.sub(r"\s+", " ", line).strip() for line in raw_text.splitlines() if line.strip()]

            title = lines[0] if lines else f"Slide {page_num}"
            if len(title) > 72:
                title = title[:69].rsplit(" ", 1)[0] + "..."

            bullets: List[str] = []
            for line in lines[1:]:
                cleaned = line.lstrip("•·-*▪▸◦ \t")
                if len(cleaned) >= 4:
                    bullets.append(cleaned)
            if not bullets and len(lines) > 1:
                bullets = lines[1:6]
            if not bullets:
                bullets = [raw_text[:180]] if raw_text else ["Visual diagram or image-only slide."]

            has_ocr = len(raw_text) < 40
            slides.append(
                SlidePage(
                    page_number=page_num,
                    title=title,
                    extracted_text=raw_text if raw_text else f"Slide {page_num}: Visual content (OCR recommended for scanned diagrams).",
                    has_ocr=has_ocr,
                    thumbnail_color=SLIDE_COLORS[idx % len(SLIDE_COLORS)],
                    bullets=bullets[:8],
                )
            )

        return slides, total_pages

    @staticmethod
    def parse_subtitle_or_text(file_path: Path) -> Tuple[List[TranscriptSegment], float]:
        """Parses .srt, .vtt, .txt, or .md files into timestamped transcript segments."""
        raw = file_path.read_text(encoding="utf-8", errors="replace").strip()
        ext = file_path.suffix.lower()
        segments: List[TranscriptSegment] = []

        if ext in {".srt", ".vtt"}:
            pattern = re.compile(
                r"(\d{1,2}:\d{2}(?::\d{2})?[.,]\d{1,3})\s*-->\s*(\d{1,2}:\d{2}(?::\d{2})?[.,]\d{1,3})\s*\n(.*?)(?=\n\s*\n|\Z)",
                re.DOTALL,
            )
            for idx, match in enumerate(pattern.finditer(raw)):
                start_s = _parse_timestamp_to_seconds(match.group(1))
                end_s = _parse_timestamp_to_seconds(match.group(2))
                text = re.sub(r"<[^>]+>", "", match.group(3))
                text = _clean_caption_text(text)
                if text:
                    segments.append(
                        TranscriptSegment(
                            id=f"seg-{idx + 1}",
                            start_time=round(start_s, 1),
                            end_time=round(max(end_s, start_s + 5.0), 1),
                            speaker="Lecturer",
                            text=text,
                        )
                    )

        if not segments:
            paragraphs = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", raw) if p.strip()]
            if not paragraphs and raw:
                paragraphs = [raw]
            cursor = 0.0
            for idx, para in enumerate(paragraphs):
                words = len(para.split())
                seg_dur = max(20.0, round(words / 2.2, 1))
                segments.append(
                    TranscriptSegment(
                        id=f"seg-{idx + 1}",
                        start_time=round(cursor, 1),
                        end_time=round(cursor + seg_dur, 1),
                        speaker="Lecturer",
                        text=para,
                    )
                )
                cursor += seg_dur

        duration = segments[-1].end_time if segments else 60.0
        return segments, duration

    @staticmethod
    def fetch_youtube_transcript(url: str) -> Tuple[List[TranscriptSegment], float]:
        """
        Fetches real captions/transcript from YouTube and merges short caption lines
        into ~45-second readable transcript segments with accurate timestamps.
        """
        video_id = extract_youtube_video_id(url)
        if not video_id:
            return [], 0.0

        try:
            ytt = YouTubeTranscriptApi()
            transcript_list = ytt.list(video_id)
            chosen = None
            for langs in (["en", "en-US", "en-GB", "en-IN"],):
                try:
                    chosen = transcript_list.find_transcript(langs)
                    break
                except Exception:
                    pass

            if chosen is None:
                available = list(transcript_list)
                if available:
                    first = available[0]
                    chosen = first.translate("en") if getattr(first, "is_translatable", False) else first

            if chosen is None:
                return [], 0.0

            raw_snippets = list(chosen.fetch())
        except Exception as exc:
            logger.warning("Could not fetch YouTube transcript for %s: %s", video_id, exc)
            return [], 0.0

        if not raw_snippets:
            return [], 0.0

        # Merge short caption snippets into ~45-second / ~90-word blocks
        segments: List[TranscriptSegment] = []
        buf_texts: List[str] = []
        buf_start: Optional[float] = None
        buf_end: float = 0.0
        buf_words = 0

        for item in raw_snippets:
            raw_text = getattr(item, "text", None) or (item.get("text", "") if isinstance(item, dict) else "")
            start = float(getattr(item, "start", 0.0) if hasattr(item, "start") else item.get("start", 0.0))
            dur = float(getattr(item, "duration", 3.0) if hasattr(item, "duration") else item.get("duration", 3.0))

            cleaned = _clean_caption_text(raw_text)
            if not cleaned:
                continue

            if buf_start is None:
                buf_start = start

            buf_texts.append(cleaned)
            buf_end = max(buf_end, start + dur)
            buf_words += len(cleaned.split())

            if (buf_end - buf_start >= 45.0) or (buf_words >= 95):
                segments.append(
                    TranscriptSegment(
                        id=f"seg-{len(segments) + 1}",
                        start_time=round(buf_start, 1),
                        end_time=round(buf_end, 1),
                        speaker="Lecturer",
                        text=" ".join(buf_texts),
                    )
                )
                buf_texts = []
                buf_start = None
                buf_words = 0

        if buf_texts and buf_start is not None:
            segments.append(
                TranscriptSegment(
                    id=f"seg-{len(segments) + 1}",
                    start_time=round(buf_start, 1),
                    end_time=round(buf_end, 1),
                    speaker="Lecturer",
                    text=" ".join(buf_texts),
                )
            )

        total_duration = segments[-1].end_time if segments else 0.0
        logger.info("Extracted %d merged transcript segments (%.1fs) for YouTube %s", len(segments), total_duration, video_id)
        return segments, total_duration

    @staticmethod
    def build_media_transcript_placeholder(title: str, duration: float = 600.0, source_note: str = "") -> List[TranscriptSegment]:
        """Fallback segments when a media file/URL has no extractable captions or ASR key."""
        labels = [
            (0.0, 90.0, f"Introduction to {title}: motivating problem, learning objectives, and roadmap. {source_note}".strip()),
            (90.0, 220.0, f"Core definitions, notation, and foundational assumptions underlying {title}."),
            (220.0, 380.0, f"Step-by-step walkthrough of the primary method and key derivations in {title}."),
            (380.0, 500.0, f"Worked examples, trade-offs, and common pitfalls when applying {title}."),
            (500.0, max(560.0, duration), f"Summary of essential takeaways and follow-up study for {title}."),
        ]
        segments: List[TranscriptSegment] = []
        for idx, (start_t, end_t, text) in enumerate(labels):
            segments.append(
                TranscriptSegment(
                    id=f"seg-{idx + 1}",
                    start_time=start_t,
                    end_time=min(end_t, duration) if duration > end_t else end_t,
                    speaker="Lecturer",
                    text=text,
                )
            )
        return segments

    @staticmethod
    async def fetch_url_metadata(url: str) -> Tuple[str, Optional[str]]:
        """Fetches a clean video title and author using YouTube oEmbed when reachable."""
        parsed = urlparse(url)
        host = parsed.netloc.lower()
        is_youtube = "youtube.com" in host or "youtu.be" in host

        if is_youtube:
            try:
                async with httpx.AsyncClient(timeout=6.0, follow_redirects=True) as client:
                    resp = await client.get(
                        "https://www.youtube.com/oembed",
                        params={"url": url, "format": "json"},
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        title = str(data.get("title") or "").strip()
                        author = str(data.get("author_name") or "").strip() or "YouTube Educator"
                        if title:
                            return title, author
            except Exception:
                pass
            return "YouTube Video Lecture", "YouTube Educator"

        last_segment = next(
            (seg for seg in reversed(parsed.path.split("/")) if seg.strip()),
            "",
        )
        if last_segment:
            clean = os.path.splitext(last_segment)[0].replace("-", " ").replace("_", " ").strip()
            if clean:
                return clean.title(), parsed.netloc.replace("www.", "") or "Web Instructor"
        return "Online Video Lecture", parsed.netloc.replace("www.", "") or "Web Instructor"
