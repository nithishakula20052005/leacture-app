from __future__ import annotations

from typing import List

from ..models import Chunk, LectureType, SlidePage, TranscriptSegment


class LectureChunker:
    """Splits extracted transcripts and slides into overlapping, citation-aware chunks."""

    @staticmethod
    def chunk_transcript(
        lecture_id: str,
        segments: List[TranscriptSegment],
        source_type: LectureType = "audio",
        max_words: int = 120,
    ) -> List[Chunk]:
        chunks: List[Chunk] = []
        if not segments:
            return chunks

        buffer: List[TranscriptSegment] = []
        buffer_words = 0

        def flush() -> None:
            if not buffer:
                return
            combined = " ".join(s.text.strip() for s in buffer if s.text.strip())
            if not combined:
                return
            idx = len(chunks) + 1
            tokens = max(8, int(len(combined.split()) * 1.3))
            chunks.append(
                Chunk(
                    id=f"chunk-{lecture_id}-{idx}",
                    lecture_id=lecture_id,
                    source_type=source_type,
                    location_type="timestamp",
                    start_time=buffer[0].start_time,
                    end_time=buffer[-1].end_time,
                    text=combined,
                    tokens=tokens,
                    embedding_dim=512,
                )
            )

        for seg in segments:
            seg_words = len(seg.text.split())
            if buffer and buffer_words + seg_words > max_words:
                flush()
                # Keep one segment overlap for retrieval continuity
                last = buffer[-1]
                buffer = [last]
                buffer_words = len(last.text.split())
            buffer.append(seg)
            buffer_words += seg_words

        flush()
        return chunks

    @staticmethod
    def chunk_slides(lecture_id: str, slides: List[SlidePage]) -> List[Chunk]:
        chunks: List[Chunk] = []
        for slide in slides:
            parts = [slide.title]
            if slide.bullets:
                parts.append(" ".join(slide.bullets))
            elif slide.extracted_text:
                parts.append(slide.extracted_text)
            content = ". ".join(p.strip() for p in parts if p.strip())
            tokens = max(8, int(len(content.split()) * 1.3))
            chunks.append(
                Chunk(
                    id=f"chunk-{lecture_id}-p{slide.page_number}",
                    lecture_id=lecture_id,
                    source_type="pdf",
                    location_type="page",
                    page_number=slide.page_number,
                    text=content,
                    tokens=tokens,
                    embedding_dim=512,
                )
            )
        return chunks
