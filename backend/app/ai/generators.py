from __future__ import annotations

import math
import re
import uuid
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple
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
from .llm import LLMClient
from .rag import chunk_to_citation


def _smart_truncate(text: str, max_len: int) -> str:
    """Truncates cleanly at a word boundary without ever cutting a word in half."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if len(cleaned) <= max_len:
        return cleaned
    cut = cleaned[: max_len - 1].rsplit(" ", 1)[0].rstrip(".,;:|- ")
    if not cut:
        cut = cleaned[: max_len - 1]
    return cut + "…"


def _clean_short_title(title: str) -> str:
    """Removes noisy pipe suffixes for clean slide/topic headers while keeping meaning."""
    cleaned = re.sub(r"\s+", " ", title).strip()
    if "|" in cleaned:
        parts = [p.strip() for p in cleaned.split("|") if p.strip()]
        if len(parts) >= 2 and len(parts[0]) <= 24:
            cleaned = f"{parts[0]}: {parts[1]}"
        else:
            cleaned = parts[0]
    return _smart_truncate(cleaned, 58)


def _split_sentences(text: str) -> List[str]:
    cleaned = re.sub(r"\s+", " ", text).strip()
    parts = re.split(r"(?<=[.!?])\s+", cleaned)
    return [p.strip() for p in parts if len(p.strip()) > 16]


CONVERSATIONAL_NOISE_RE = re.compile(
    r"^(?:hello|hi|hey|okay|ok|so|well|now|yes|yeah|no|thank you|thanks|very good morning|"
    r"good morning|good evening|good afternoon|please|can you|are you|let us see|let's see|"
    r"we will see|you can see|that's it|got it|right|correct|am i audible)\b",
    re.IGNORECASE,
)

TOPIC_STOPWORDS = {
    "the", "and", "for", "are", "but", "not", "you", "all", "any", "can", "had", "her", "was",
    "one", "our", "out", "day", "get", "has", "him", "his", "how", "man", "new", "now", "old",
    "see", "two", "way", "who", "boy", "did", "its", "let", "put", "say", "she", "too", "use",
    "about", "above", "after", "again", "against", "almost", "along", "already", "also",
    "always", "among", "another", "answer", "anything", "around", "because", "become",
    "before", "being", "below", "between", "both", "called", "cannot", "certain",
    "change", "check", "clear", "clearly", "coming", "could", "course", "doing",
    "during", "either", "enough", "every", "everyone", "everything", "example", "first",
    "found", "from", "given", "going", "good", "great", "having", "hello", "hence",
    "here", "however", "important", "into", "just", "know", "known", "later", "least",
    "lecture", "like", "look", "looks", "made", "make", "makes", "many", "maybe",
    "means", "might", "more", "morning", "most", "much", "must", "need", "never",
    "next", "nothing", "now", "number", "okay", "only", "order", "other", "others",
    "over", "part", "particular", "people", "please", "point", "points", "possible",
    "previous", "probably", "question", "questions", "quite", "rather", "really",
    "remember", "right", "said", "same", "saying", "says", "second", "seen", "should",
    "show", "shows", "simply", "since", "slide", "some", "something", "sometimes",
    "start", "started", "starting", "still", "subject", "such", "sure", "take",
    "taking", "tell", "telling", "thank", "thanks", "that", "their", "them", "then",
    "there", "these", "they", "thing", "things", "think", "this", "those", "though",
    "three", "through", "time", "today", "together", "told", "towards", "understand",
    "understood", "until", "upon", "used", "using", "usually", "very", "want", "wanted",
    "well", "were", "what", "whatever", "when", "where", "whether", "which", "while",
    "whose", "will", "with", "within", "without", "would", "yeah", "your", "yourself",
}


def _extract_keyphrases(text: str, idf: Dict[str, float], top_n: int = 3) -> List[str]:
    words = re.findall(r"\b[a-zA-Z][a-zA-Z0-9\-]{2,}\b", text.lower())
    filtered = [w for w in words if w not in TOPIC_STOPWORDS]
    if not filtered:
        return []
    tf = Counter(filtered)
    scored = [(w, count * idf.get(w, 1.0)) for w, count in tf.items()]
    scored.sort(key=lambda x: x[1], reverse=True)
    return [w.capitalize() for w, _ in scored[:top_n]]


def _build_corpus_idf(chunks: List[Chunk]) -> Dict[str, float]:
    n_docs = max(1, len(chunks))
    df: Counter[str] = Counter()
    for ch in chunks:
        words = set(re.findall(r"\b[a-zA-Z][a-zA-Z0-9\-]{2,}\b", ch.text.lower()))
        df.update(w for w in words if w not in TOPIC_STOPWORDS)
    return {w: math.log((1 + n_docs) / (1 + c)) + 1.0 for w, c in df.items()}


def _rank_sentences(chunk: Chunk, idf: Dict[str, float], top_n: int = 3) -> List[str]:
    sentences = _split_sentences(chunk.text)
    scored: List[Tuple[float, str]] = []
    for sent in sentences:
        # Skip short conversational greetings/fillers or mid-sentence lowercase fragments
        if len(sent) < 28 or not sent[0].isupper():
            continue
        if CONVERSATIONAL_NOISE_RE.match(sent) and len(sent) < 75:
            continue
        words = [w for w in re.findall(r"\b[a-zA-Z][a-zA-Z0-9\-]{2,}\b", sent.lower()) if w not in TOPIC_STOPWORDS]
        if len(words) < 3:
            continue
        # Prefer medium-length informative sentences (45-160 chars)
        info_score = sum(idf.get(w, 1.0) for w in set(words)) / math.sqrt(len(words) + 1)
        if 45 <= len(sent) <= 165:
            info_score *= 1.2
        scored.append((info_score, sent))

    scored.sort(key=lambda x: x[0], reverse=True)
    results = [s for _, s in scored[:top_n]]
    if not results and sentences:
        results = [s for s in sentences if len(s) >= 24][:top_n]
    return results


def _make_topic_heading(chunk: Chunk, idf: Dict[str, float], fallback_idx: int) -> str:
    phrases = _extract_keyphrases(chunk.text, idf, top_n=3)
    if len(phrases) >= 2:
        return " & ".join(phrases[:2]) if len(phrases) == 2 else f"{phrases[0]}, {phrases[1]} & {phrases[2]}"
    if phrases:
        return f"Core Concept: {phrases[0]}"
    return f"Lecture Section {fallback_idx + 1}"


def _sample_chunks_evenly(chunks: List[Chunk], max_items: int = 8) -> List[Chunk]:
    if len(chunks) <= max_items:
        return chunks
    pool = chunks
    if len(chunks) >= 14:
        # Skip intro greeting & sign-off chatter at the very edges
        trim = max(1, len(chunks) // 18)
        pool = chunks[trim:-trim] or chunks
    if len(pool) <= max_items:
        return pool
    step = (len(pool) - 1) / (max_items - 1)
    indices = sorted({round(i * step) for i in range(max_items)})
    return [pool[i] for i in indices]


def _build_lecture_excerpt_for_llm(title: str, chunks: List[Chunk]) -> str:
    sampled = _sample_chunks_evenly(chunks, max_items=14)
    lines: List[str] = [f"LECTURE TITLE: {title}", ""]
    total_chars = 0
    for chunk in sampled:
        cit = chunk_to_citation(chunk)
        snippet = _smart_truncate(chunk.text, 850)
        entry = f"[{cit.label}] {snippet}"
        if total_chars + len(entry) > 11500:
            break
        lines.append(entry)
        total_chars += len(entry)
    return "\n\n".join(lines)


def _resolve_citation(ref_label: str, chunks: List[Chunk], is_pdf: bool) -> Citation:
    """Matches an LLM-supplied label like '08:42' or 'Slide 4' back to a real chunk citation."""
    norm = ref_label.strip().lower()
    for chunk in chunks:
        cit = chunk_to_citation(chunk)
        if cit.label.lower() == norm:
            return cit
    # Try numeric match (minutes:seconds or slide number)
    if is_pdf:
        m = re.search(r"(\d+)", norm)
        if m:
            page = int(m.group(1))
            for chunk in chunks:
                if chunk.page_number == page:
                    return chunk_to_citation(chunk)
    else:
        m = re.search(r"(\d{1,2}):(\d{2})", norm)
        if m:
            target_sec = int(m.group(1)) * 60 + int(m.group(2))
            best_chunk = min(chunks, key=lambda c: abs((c.start_time or 0.0) - target_sec), default=None)
            if best_chunk is not None:
                return chunk_to_citation(best_chunk)
    return chunk_to_citation(chunks[0]) if chunks else Citation(
        type="page" if is_pdf else "timestamp",
        value=1.0 if is_pdf else 0.0,
        label="Slide 1" if is_pdf else "00:00",
    )


class StudyContentGenerator:
    """
    Generates interactive notes, PPT slide decks, quizzes, and similar video links.
    Uses configured LLM (Gemini/OpenAI) for high-quality synthesis over real transcript/PDF chunks,
    with a clean word-boundary extractive fallback when running offline.
    """

    @staticmethod
    def _synthesize_with_llm(title: str, chunks: List[Chunk], is_pdf: bool) -> Optional[Dict[str, Any]]:
        if not chunks or not LLMClient.is_configured():
            return None

        excerpt = _build_lecture_excerpt_for_llm(title, chunks)
        ref_example = "Slide 1" if is_pdf else "02:15"
        system_prompt = (
            "You are an expert academic study designer for LearnEasy. Given timestamped or slide-indexed "
            "excerpts from a real lecture, synthesize clear, accurate, concise study materials as valid JSON. "
            "Never truncate words mid-word, never include raw URLs in bullet points, and ground every citation "
            f"in the provided [{ref_example}] labels."
        )
        user_prompt = f"""Analyze this lecture and return a single JSON object with keys:
1. "overview": string (2-3 clear sentences summarizing the actual concepts taught)
2. "key_takeaways": array of 4 concise strings
3. "topics": array of 4-5 objects, each with:
   - "title": short topic name (<= 55 chars)
   - "citation_label": exact label from excerpts (e.g. "{ref_example}")
   - "tag": 1-2 word category (e.g. "Foundations", "Core Theory", "Examples")
   - "summary": 1-2 clear sentences
   - "bullets": array of 3 concise points
   - "eli5_explanation": 1-2 sentence beginner analogy
   - "mini_quiz": {{"question": str, "options": [str, str, str], "answer": 0|1|2, "explanation": str}}
4. "slides": array of 6-7 presentation slides (Slide 1 = title overview, Slides 2-6 = core concepts taught in the lecture, Final Slide = summary/takeaways), each with:
   - "title": crisp slide title (<= 46 chars, complete words)
   - "subtitle": short subtitle (<= 60 chars)
   - "bullets": 3-4 concise bullet points (each <= 105 chars, complete sentences/phrases, NO raw URLs)
   - "key_takeaway": 1 crisp takeaway sentence (<= 115 chars)
   - "citation_label": matching label from excerpts
   - "speaker_notes": 2 sentences of helpful presenter notes
5. "quiz": array of 4 conceptual multiple-choice questions testing actual understanding of the lecture content:
   - "question": clear question string
   - "options": array of 4 distinct plausible options
   - "correct_answer": integer 0-3
   - "explanation": 1-2 sentence explanation
   - "citation_label": matching label from excerpts

EXCERPTS:
{excerpt}"""
        return LLMClient.generate_json(system_prompt, user_prompt, max_tokens=2800)

    @staticmethod
    def generate_all(title: str, chunks: List[Chunk], is_pdf: bool = False):
        """Generates notes, PPT slides, quiz, and similar videos in a single LLM pass."""
        llm_data = StudyContentGenerator._synthesize_with_llm(title, chunks, is_pdf) or {}
        notes = StudyContentGenerator.generate_notes(title, chunks, is_pdf=is_pdf, llm_data=llm_data)
        slides = StudyContentGenerator.generate_ppt_slides(title, chunks, is_pdf=is_pdf, llm_data=llm_data)
        quiz = StudyContentGenerator.generate_quiz(title, chunks, is_pdf=is_pdf, llm_data=llm_data)
        videos = StudyContentGenerator.curate_similar_videos(title)
        return notes, slides, quiz, videos

    @staticmethod
    def generate_notes(
        title: str,
        chunks: List[Chunk],
        is_pdf: bool = False,
        llm_data: Optional[Dict[str, Any]] = None,
    ) -> LectureNotes:
        if llm_data is None:
            llm_data = StudyContentGenerator._synthesize_with_llm(title, chunks, is_pdf)
        if llm_data and isinstance(llm_data.get("topics"), list) and llm_data["topics"]:
            topics: List[NoteTopic] = []
            checklist: List[NoteChecklistItem] = []
            for idx, item in enumerate(llm_data["topics"][:6]):
                cit = _resolve_citation(str(item.get("citation_label", "")), chunks, is_pdf)
                mq_raw = item.get("mini_quiz")
                mini_quiz = None
                if isinstance(mq_raw, dict) and isinstance(mq_raw.get("options"), list) and len(mq_raw["options"]) >= 2:
                    ans = int(mq_raw.get("answer", 0))
                    ans = max(0, min(ans, len(mq_raw["options"]) - 1))
                    mini_quiz = MiniQuiz(
                        question=str(mq_raw.get("question", "")),
                        options=[str(o) for o in mq_raw["options"][:4]],
                        answer=ans,
                        explanation=str(mq_raw.get("explanation", f"Covered at {cit.label}.")),
                    )
                t_title = _smart_truncate(str(item.get("title", f"Concept {idx + 1}")), 64)
                topics.append(
                    NoteTopic(
                        id=f"top-{idx + 1}",
                        title=t_title,
                        citation=cit,
                        summary=str(item.get("summary", "")),
                        bullets=[str(b) for b in (item.get("bullets") or [])[:4]],
                        eli5_explanation=str(item.get("eli5_explanation") or "") or None,
                        tag=str(item.get("tag") or "Concept"),
                        read_time="2 min read",
                        mini_quiz=mini_quiz,
                    )
                )
                checklist.append(
                    NoteChecklistItem(
                        id=f"chk-{idx + 1}",
                        text=f"Review {t_title} ({cit.label})",
                        done=idx == 0,
                        citation=cit,
                    )
                )

            takeaways = [str(t) for t in (llm_data.get("key_takeaways") or [])[:5]]
            if not takeaways:
                takeaways = [t.summary for t in topics[:3]]
            return LectureNotes(
                overview=str(llm_data.get("overview") or f"Study notes for {title}."),
                key_takeaways=takeaways,
                topics=topics,
                formulas=StudyContentGenerator._extract_formulas(chunks),
                checklist=checklist,
            )

        # Clean offline extractive fallback (TF-IDF ranked across the full lecture)
        idf = _build_corpus_idf(chunks)
        sampled = _sample_chunks_evenly(chunks, max_items=5)
        topics = []
        checklist = []
        takeaways: List[str] = []

        for idx, chunk in enumerate(sampled):
            cit = chunk_to_citation(chunk)
            ranked = _rank_sentences(chunk, idf, top_n=3)
            headline = ranked[0] if ranked else _smart_truncate(chunk.text, 140)
            topic_title = _smart_truncate(_make_topic_heading(chunk, idf, idx), 58)
            bullets = [_smart_truncate(s, 170) for s in ranked] if ranked else [_smart_truncate(chunk.text, 170)]
            tag = "Foundations" if idx == 0 else ("Core Concept" if idx < 3 else "Application")
            read_time = f"{max(1, round(len(chunk.text.split()) / 120))} min read"

            topics.append(
                NoteTopic(
                    id=f"top-{idx + 1}",
                    title=topic_title,
                    citation=cit,
                    summary=_smart_truncate(headline, 210),
                    bullets=bullets,
                    eli5_explanation=f"At {cit.label}, the instructor focuses on {topic_title.lower()}: {_smart_truncate(headline, 140)}",
                    tag=tag,
                    read_time=read_time,
                    mini_quiz=MiniQuiz(
                        question=f"Which section of the lecture covers {topic_title}?",
                        options=[
                            f"{cit.label} — {_smart_truncate(headline, 52)}",
                            "An unrelated appendix section",
                            "Not covered in this lecture",
                        ],
                        answer=0,
                        explanation=f"This topic is covered directly at {cit.label}.",
                    ),
                )
            )
            checklist.append(
                NoteChecklistItem(
                    id=f"chk-{idx + 1}",
                    text=f"Review {topic_title} ({cit.label})",
                    done=idx == 0,
                    citation=cit,
                )
            )
            if len(takeaways) < 4:
                takeaways.append(_smart_truncate(headline, 130))

        if not topics:
            default_cit = Citation(
                type="page" if is_pdf else "timestamp",
                value=1.0 if is_pdf else 0.0,
                label="Slide 1" if is_pdf else "00:00",
            )
            topics.append(
                NoteTopic(
                    id="top-1",
                    title=_clean_short_title(title),
                    citation=default_cit,
                    summary=f"Core themes and study outline for {title}.",
                    bullets=["Review primary definitions", "Verify source excerpts via citation links"],
                    tag="Overview",
                    read_time="2 min read",
                )
            )
            checklist.append(NoteChecklistItem(id="chk-1", text=f"Review {title}", done=False, citation=default_cit))
            takeaways = [f"Understand the core principles presented in {title}."]

        return LectureNotes(
            overview=f"Interactive study notes generated from **{title}**. Click any timestamp or slide citation to inspect the original passage.",
            key_takeaways=takeaways,
            topics=topics,
            formulas=StudyContentGenerator._extract_formulas(chunks),
            checklist=checklist,
        )

    @staticmethod
    def _extract_formulas(chunks: List[Chunk]) -> List[NoteFormula]:
        formulas: List[NoteFormula] = []
        for chunk in chunks:
            eq_match = re.search(r"([A-Za-z][A-Za-z0-9_()\[\]]*\s*=\s*[^.;\n]{4,44})", chunk.text)
            if eq_match:
                eq = eq_match.group(1).strip()
                lhs = eq.split("=")[0].strip()
                formulas.append(
                    NoteFormula(
                        name=f"Expression for {lhs}",
                        formula=eq,
                        explanation="Formula referenced in the lecture material.",
                        citation=chunk_to_citation(chunk),
                        breakdown=[
                            FormulaTermBreakdown(term=lhs, meaning="Target variable"),
                            FormulaTermBreakdown(term=_smart_truncate(eq.split("=")[1].strip(), 28), meaning="Right-hand expression"),
                        ],
                    )
                )
            if len(formulas) >= 2:
                break
        return formulas

    @staticmethod
    def generate_ppt_slides(
        title: str,
        chunks: List[Chunk],
        is_pdf: bool = False,
        llm_data: Optional[Dict[str, Any]] = None,
    ) -> List[PresentationSlide]:
        if llm_data is None:
            llm_data = StudyContentGenerator._synthesize_with_llm(title, chunks, is_pdf)
        if llm_data and isinstance(llm_data.get("slides"), list) and llm_data["slides"]:
            slides: List[PresentationSlide] = []
            for idx, s in enumerate(llm_data["slides"][:8]):
                cit = _resolve_citation(str(s.get("citation_label", "")), chunks, is_pdf)
                bullets = [_smart_truncate(str(b), 115) for b in (s.get("bullets") or [])[:4] if str(b).strip()]
                if not bullets:
                    bullets = ["Key concept covered in this section."]
                slides.append(
                    PresentationSlide(
                        id=f"ps-{uuid.uuid4().hex[:8]}",
                        slide_number=idx + 1,
                        title=_smart_truncate(str(s.get("title", f"Slide {idx + 1}")), 50),
                        subtitle=_smart_truncate(str(s.get("subtitle", "")), 68) if s.get("subtitle") else None,
                        bullets=bullets,
                        key_takeaway=_smart_truncate(str(s.get("key_takeaway", bullets[-1])), 120),
                        timestamp_ref=cit.label,
                        citation=cit,
                        speaker_notes=str(s.get("speaker_notes") or ""),
                        layout="title" if idx == 0 else ("highlight" if idx == len(llm_data["slides"]) - 1 else "standard"),
                    )
                )
            if slides:
                return slides

        # Clean offline fallback: TF-IDF ranked keyphrases + sentences across the entire lecture
        idf = _build_corpus_idf(chunks)
        slides = []
        sampled = _sample_chunks_evenly(chunks, max_items=5)
        first_cit = chunk_to_citation(chunks[0]) if chunks else Citation(
            type="page" if is_pdf else "timestamp",
            value=1.0 if is_pdf else 0.0,
            label="Slide 1" if is_pdf else "00:00",
        )

        slides.append(
            PresentationSlide(
                id=f"ps-{uuid.uuid4().hex[:8]}",
                slide_number=1,
                title=_clean_short_title(title),
                subtitle="Key Lecture Points & Revision Deck",
                bullets=[
                    "Structured breakdown of core topics taught in the lecture",
                    f"Synthesized across {len(chunks)} timestamped source passages",
                    "Every slide links back to its exact reference",
                ],
                key_takeaway="Use Arrow Keys or Fullscreen mode to present and revise quickly.",
                timestamp_ref=first_cit.label,
                citation=first_cit,
                speaker_notes=f"Introduce {title} and outline the key learning objectives.",
                layout="title",
            )
        )

        for idx, chunk in enumerate(sampled):
            cit = chunk_to_citation(chunk)
            ranked = _rank_sentences(chunk, idf, top_n=3)
            slide_title = _smart_truncate(_make_topic_heading(chunk, idf, idx), 48)
            bullets = [_smart_truncate(s, 110) for s in ranked] if ranked else [_smart_truncate(chunk.text, 110)]
            slides.append(
                PresentationSlide(
                    id=f"ps-{uuid.uuid4().hex[:8]}",
                    slide_number=len(slides) + 1,
                    title=slide_title,
                    subtitle=f"Source Reference: {cit.label}",
                    bullets=bullets,
                    key_takeaway=_smart_truncate(bullets[0], 115),
                    timestamp_ref=cit.label,
                    citation=cit,
                    speaker_notes=_smart_truncate(chunk.text, 420),
                    layout="standard",
                )
            )

        slides.append(
            PresentationSlide(
                id=f"ps-{uuid.uuid4().hex[:8]}",
                slide_number=len(slides) + 1,
                title="Summary & Exam Checklist",
                subtitle="Revision Next Steps",
                bullets=[
                    "Revisit key definitions and verify cited lecture moments",
                    "Test your recall in the Quiz & Review tab",
                    "Use the AI Assistant to clarify difficult concepts",
                ],
                key_takeaway=f"Active recall + source verification builds mastery of {_clean_short_title(title)}.",
                timestamp_ref=first_cit.label,
                citation=first_cit,
                speaker_notes="Wrap up with Q&A and active recall practice.",
                layout="highlight",
            )
        )
        return slides

    @staticmethod
    def generate_quiz(
        title: str,
        chunks: List[Chunk],
        is_pdf: bool = False,
        llm_data: Optional[Dict[str, Any]] = None,
    ) -> List[QuizQuestion]:
        if llm_data is None:
            llm_data = StudyContentGenerator._synthesize_with_llm(title, chunks, is_pdf)
        if llm_data and isinstance(llm_data.get("quiz"), list) and llm_data["quiz"]:
            questions: List[QuizQuestion] = []
            for q in llm_data["quiz"][:6]:
                opts = [str(o) for o in (q.get("options") or [])[:4]]
                if len(opts) < 2:
                    continue
                cit = _resolve_citation(str(q.get("citation_label", "")), chunks, is_pdf)
                ans = max(0, min(int(q.get("correct_answer", 0)), len(opts) - 1))
                questions.append(
                    QuizQuestion(
                        id=f"qz-{uuid.uuid4().hex[:8]}",
                        question=str(q.get("question", "")),
                        options=opts,
                        correct_answer=ans,
                        explanation=str(q.get("explanation", f"Verified at {cit.label}.")),
                        citation=cit,
                    )
                )
            if questions:
                return questions

        idf = _build_corpus_idf(chunks)
        questions = []
        sampled = _sample_chunks_evenly(chunks, max_items=4)
        for idx, chunk in enumerate(sampled):
            cit = chunk_to_citation(chunk)
            ranked = _rank_sentences(chunk, idf, top_n=1)
            statement = _smart_truncate(ranked[0] if ranked else chunk.text, 130)
            if not statement:
                continue

            distractors = [
                "It asserts that all input variables must remain constant and ignored.",
                "It eliminates the need for any underlying mathematical model.",
                "It applies exclusively to unrelated hardware networking protocols.",
            ]
            insert_pos = idx % 4
            options = list(distractors)
            options.insert(insert_pos, statement)

            questions.append(
                QuizQuestion(
                    id=f"qz-{uuid.uuid4().hex[:8]}",
                    question=f"According to {cit.label}, which statement accurately reflects this part of the lecture?",
                    options=options,
                    correct_answer=insert_pos,
                    explanation=f"Verified directly from {cit.label}: \"{_smart_truncate(chunk.text, 170)}\"",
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
                    question=f"What is the recommended study workflow for {_clean_short_title(title)}?",
                    options=[
                        "Review cited notes, test with quizzes, and ask the AI Assistant",
                        "Skip source verification completely",
                        "Ignore timestamps and slide references",
                        "Memorize without practicing recall",
                    ],
                    correct_answer=0,
                    explanation="Combining active recall with verifiable citations produces the strongest retention.",
                    citation=cit,
                )
            )
        return questions

    @staticmethod
    def curate_similar_videos(topic: str) -> List[RecommendedVideo]:
        clean_topic = _clean_short_title(topic) or "Computer Science Lecture"
        q = quote_plus(clean_topic)
        return [
            RecommendedVideo(
                id=f"vid-{uuid.uuid4().hex[:6]}-yt",
                title=f"Visual Explanation: {clean_topic}",
                channel="YouTube Lectures",
                url=f"https://www.youtube.com/results?search_query={q}+lecture+explained",
                thumbnail_url="https://images.unsplash.com/photo-1509228468518-180dd4864904?w=600&auto=format&fit=crop&q=80",
                duration="Search",
                platform="YouTube",
                description=f"Curated YouTube search for top visual tutorials explaining {clean_topic}.",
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
