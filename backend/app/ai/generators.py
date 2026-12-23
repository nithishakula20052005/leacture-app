from __future__ import annotations

import re
import uuid
from typing import List
from urllib.parse import quote_plus

from ..models import (
    Chunk,
    Citation,
    FormulaTermBreakdown,
    LectureNotes,
    MiniQuiz,
    NoteChecklistItem,
    NoteFormula,
    NoteTopic,
    PresentationSlide,
    QuizQuestion,
    RecommendedVideo,
)
from .rag import chunk_to_citation


def _split_sentences(text: str) -> List[str]:
    cleaned = re.sub(r"\s+", " ", text).strip()
    parts = re.split(r"(?<=[.!?])\s+", cleaned)
    return [p.strip() for p in parts if len(p.strip()) > 12]


class StudyContentGenerator:
    """Builds interactive notes, PPT slide decks, quizzes, and similar video links from ingested chunks."""

    @staticmethod
    def generate_notes(title: str, chunks: List[Chunk], is_pdf: bool = False) -> LectureNotes:
        selected = chunks[:5] if chunks else []
        topics: List[NoteTopic] = []
        checklist: List[NoteChecklistItem] = []
        takeaways: List[str] = []

        for idx, chunk in enumerate(selected):
            cit = chunk_to_citation(chunk)
            sentences = _split_sentences(chunk.text)
            headline = sentences[0] if sentences else chunk.text[:80]
            topic_title = headline[:58].rstrip(".,;: ") + ("..." if len(headline) > 58 else "")
            if not topic_title:
                topic_title = f"Key Concept {idx + 1}"

            bullets = sentences[1:4] if len(sentences) > 1 else [chunk.text[:160]]
            tag = "Foundations" if idx == 0 else ("Core Concept" if idx < 3 else "Application")
            read_time = f"{max(1, round(len(chunk.text.split()) / 120))} min read"

            mini_quiz = MiniQuiz(
                question=f"Which section covers: \"{topic_title[:50]}\"?",
                options=[
                    f"{cit.label} — {headline[:48]}",
                    "An unrelated appendix topic",
                    "Historical trivia not discussed in this lecture",
                ],
                answer=0,
                explanation=f"This concept is directly introduced at {cit.label}.",
            )

            topics.append(
                NoteTopic(
                    id=f"top-{idx + 1}",
                    title=topic_title,
                    citation=cit,
                    summary=headline[:220],
                    bullets=[b[:180] for b in bullets],
                    eli5_explanation=(
                        f"Think of {topic_title.lower()} as a building block: once you understand "
                        f"what happens at {cit.label}, the rest of {title} snaps into place."
                    ),
                    tag=tag,
                    read_time=read_time,
                    mini_quiz=mini_quiz,
                )
            )

            checklist.append(
                NoteChecklistItem(
                    id=f"chk-{idx + 1}",
                    text=f"Review and summarize {topic_title} ({cit.label})",
                    done=idx == 0,
                    citation=cit,
                )
            )

            if len(takeaways) < 4:
                takeaways.append(headline[:140])

        if not topics:
            default_cit = Citation(
                type="page" if is_pdf else "timestamp",
                value=1.0 if is_pdf else 0.0,
                label="Slide 1" if is_pdf else "00:00",
            )
            topics.append(
                NoteTopic(
                    id="top-1",
                    title=f"Overview of {title}",
                    citation=default_cit,
                    summary=f"Core themes and study outline extracted from {title}.",
                    bullets=["Review primary definitions", "Verify source excerpts via citation links"],
                    eli5_explanation=f"Start here to get the big picture of {title}.",
                    tag="Overview",
                    read_time="2 min read",
                )
            )
            checklist.append(
                NoteChecklistItem(
                    id="chk-1",
                    text=f"Complete an initial read-through of {title}",
                    done=False,
                    citation=default_cit,
                )
            )
            takeaways = [f"Understand the core principles presented in {title}."]

        # Extract any mathematical-looking equation lines if present
        formulas: List[NoteFormula] = []
        for chunk in chunks:
            eq_match = re.search(r"([A-Za-z][A-Za-z0-9_()\[\]]*\s*=\s*[^.;\n]{4,48})", chunk.text)
            if eq_match:
                eq = eq_match.group(1).strip()
                lhs = eq.split("=")[0].strip()
                formulas.append(
                    NoteFormula(
                        name=f"Expression for {lhs}",
                        formula=eq,
                        explanation=f"Equation identified in the source lecture material.",
                        citation=chunk_to_citation(chunk),
                        breakdown=[
                            FormulaTermBreakdown(term=lhs, meaning="Target quantity on the left-hand side"),
                            FormulaTermBreakdown(term=eq.split("=")[1].strip()[:28], meaning="Defining relationship from lecture"),
                        ],
                    )
                )
            if len(formulas) >= 2:
                break

        return LectureNotes(
            overview=f"Interactive study notes automatically generated from **{title}**. Click any timestamp or slide citation to inspect the original source passage.",
            key_takeaways=takeaways,
            topics=topics,
            formulas=formulas,
            checklist=checklist,
        )

    @staticmethod
    def generate_ppt_slides(title: str, chunks: List[Chunk], is_pdf: bool = False) -> List[PresentationSlide]:
        slides: List[PresentationSlide] = []
        first_ref = "Slide 1" if is_pdf else "00:00"
        first_cit = chunk_to_citation(chunks[0]) if chunks else Citation(
            type="page" if is_pdf else "timestamp",
            value=1.0 if is_pdf else 0.0,
            label=first_ref,
        )

        # Slide 1: Cover slide
        slides.append(
            PresentationSlide(
                id=f"ps-{uuid.uuid4().hex[:8]}",
                slide_number=1,
                title=title,
                subtitle="Key Lecture Points & Revision Deck",
                bullets=[
                    "Structured summary of essential concepts & takeaways",
                    f"Built from {len(chunks)} indexed source passages",
                    "Every slide links back to its exact timestamp or slide reference",
                ],
                key_takeaway="Use Arrow Keys or Fullscreen mode to present and revise quickly.",
                timestamp_ref=first_cit.label,
                citation=first_cit,
                speaker_notes=f"Introduce {title} and walk through the main learning objectives.",
                layout="title",
            )
        )

        # Content slides from actual chunks
        for idx, chunk in enumerate(chunks[:5]):
            cit = chunk_to_citation(chunk)
            sentences = _split_sentences(chunk.text)
            slide_title = (sentences[0] if sentences else chunk.text)[:56].rstrip(".,;: ")
            if not slide_title:
                slide_title = f"Core Point {idx + 1}"
            bullets = [s[:130] for s in sentences[:4]] if sentences else [chunk.text[:140]]
            slides.append(
                PresentationSlide(
                    id=f"ps-{uuid.uuid4().hex[:8]}",
                    slide_number=len(slides) + 1,
                    title=slide_title,
                    subtitle=f"Source Reference: {cit.label}",
                    bullets=bullets,
                    key_takeaway=bullets[-1][:120],
                    timestamp_ref=cit.label,
                    citation=cit,
                    speaker_notes=chunk.text[:450],
                    layout="standard",
                )
            )

        # Summary slide
        slides.append(
            PresentationSlide(
                id=f"ps-{uuid.uuid4().hex[:8]}",
                slide_number=len(slides) + 1,
                title="Summary & Next Steps",
                subtitle="Exam Revision Checklist",
                bullets=[
                    "Revisit highlighted concepts and verify source citations",
                    "Test your recall using the Quiz & Review tab",
                    "Ask the AI Assistant to clarify any tricky derivation",
                ],
                key_takeaway=f"Consistent active recall cements mastery of {title}.",
                timestamp_ref=first_cit.label,
                citation=first_cit,
                speaker_notes="Wrap up the session with a quick Q&A and quiz review.",
                layout="highlight",
            )
        )
        return slides

    @staticmethod
    def generate_quiz(title: str, chunks: List[Chunk], is_pdf: bool = False) -> List[QuizQuestion]:
        questions: List[QuizQuestion] = []
        sample_chunks = chunks[:4]

        for idx, chunk in enumerate(sample_chunks):
            cit = chunk_to_citation(chunk)
            sentences = _split_sentences(chunk.text)
            statement = (sentences[0] if sentences else chunk.text).strip()[:140]
            if not statement:
                continue

            correct_opt = statement
            distractors = [
                "It asserts that all input values must remain constant and ignored.",
                "It eliminates the need for any underlying data structure or model.",
                "It applies only to unrelated hardware networking protocols.",
            ]
            # Rotate correct answer position deterministically
            insert_pos = idx % 4
            options = list(distractors)
            options.insert(insert_pos, correct_opt)

            questions.append(
                QuizQuestion(
                    id=f"qz-{uuid.uuid4().hex[:8]}",
                    question=f"According to {cit.label} in \"{title}\", which statement best matches the lecture material?",
                    options=options,
                    correct_answer=insert_pos,
                    explanation=f"Verified directly from {cit.label}: \"{chunk.text[:180]}\"",
                    citation=cit,
                )
            )

        if not questions:
            cit = Citation(
                type="page" if is_pdf else "timestamp",
                value=1.0 if is_pdf else 0.0,
                label="Slide 1" if is_pdf else "00:00",
            )
            questions.append(
                QuizQuestion(
                    id=f"qz-{uuid.uuid4().hex[:8]}",
                    question=f"What is the best study workflow after uploading {title}?",
                    options=[
                        "Review cited notes, test with quizzes, and ask the AI Assistant",
                        "Skip source verification completely",
                        "Ignore timestamps and slide references",
                        "Memorize without practicing recall",
                    ],
                    correct_answer=0,
                    explanation="Combining active recall with verifiable source citations produces the strongest retention.",
                    citation=cit,
                )
            )
        return questions

    @staticmethod
    def curate_similar_videos(topic: str) -> List[RecommendedVideo]:
        q = quote_plus(topic)
        clean_topic = topic.strip() or "Computer Science Lecture"
        return [
            RecommendedVideo(
                id=f"vid-{uuid.uuid4().hex[:6]}-yt",
                title=f"Visual Explanation: {clean_topic}",
                channel="YouTube Lectures",
                url=f"https://www.youtube.com/results?search_query={q}+lecture+explained",
                thumbnail_url="https://images.unsplash.com/photo-1509228468518-180dd4864904?w=600&auto=format&fit=crop&q=80",
                duration="Search",
                platform="YouTube",
                description=f"Curated YouTube search for top visual tutorials and animations explaining {clean_topic}.",
                topics=["Visual Guide", "Tutorials", "Intuition"],
                relevance_score=97,
            ),
            RecommendedVideo(
                id=f"vid-{uuid.uuid4().hex[:6]}-mit",
                title=f"MIT OpenCourseWare: {clean_topic}",
                channel="MIT OCW",
                url=f"https://ocw.mit.edu/search/?q={q}",
                thumbnail_url="https://images.unsplash.com/photo-1516321318423-f06f85e504b3?w=600&auto=format&fit=crop&q=80",
                duration="Full Course",
                platform="MIT OCW",
                description=f"University-level lectures, problem sets, and notes related to {clean_topic}.",
                topics=["MIT OCW", "Academic", "Deep Dive"],
                relevance_score=95,
            ),
            RecommendedVideo(
                id=f"vid-{uuid.uuid4().hex[:6]}-stf",
                title=f"Stanford Online: {clean_topic}",
                channel="Stanford Online",
                url=f"https://www.youtube.com/results?search_query=Stanford+{q}+lecture",
                thumbnail_url="https://images.unsplash.com/photo-1522202176988-66273c2fd55f?w=600&auto=format&fit=crop&q=80",
                duration="Lecture",
                platform="Stanford",
                description=f"Stanford engineering and CS lecture recordings covering {clean_topic}.",
                topics=["Stanford", "University", "Theory"],
                relevance_score=93,
            ),
            RecommendedVideo(
                id=f"vid-{uuid.uuid4().hex[:6]}-cr",
                title=f"Coursera Guided Modules: {clean_topic}",
                channel="Coursera",
                url=f"https://www.coursera.org/search?query={q}",
                thumbnail_url="https://images.unsplash.com/photo-1555066931-4365d14bab8c?w=600&auto=format&fit=crop&q=80",
                duration="Course",
                platform="Coursera",
                description=f"Structured guided videos and graded exercises on {clean_topic}.",
                topics=["Coursera", "Structured", "Practice"],
                relevance_score=90,
            ),
        ]
