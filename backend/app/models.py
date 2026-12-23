from __future__ import annotations

from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    """Base model that uses snake_case in Python and camelCase on JSON wire."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        serialize_by_alias=True,
    )


LectureType = Literal["audio", "video", "pdf"]
LocationType = Literal["timestamp", "page"]
JobStatusEnum = Literal[
    "idle",
    "uploading",
    "parsing",
    "transcribing",
    "chunking",
    "vector_indexing",
    "ready",
    "error",
]
VideoPlatform = Literal["YouTube", "MIT OCW", "Stanford", "Coursera"]


class Citation(CamelModel):
    type: LocationType
    value: float
    label: str
    chunk_id: Optional[str] = None
    snippet: Optional[str] = None


class Chunk(CamelModel):
    id: str
    lecture_id: str
    source_type: LectureType
    location_type: LocationType
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    page_number: Optional[int] = None
    text: str
    tokens: int
    embedding_dim: int = 512


class TranscriptSegment(CamelModel):
    id: str
    start_time: float
    end_time: float
    speaker: Optional[str] = "Lecturer"
    text: str


class SlidePage(CamelModel):
    page_number: int
    title: str
    extracted_text: str
    has_ocr: bool = False
    thumbnail_color: Optional[str] = "#1e1b4b"
    bullets: List[str] = Field(default_factory=list)


class MiniQuiz(CamelModel):
    question: str
    options: List[str]
    answer: int
    explanation: str


class NoteTopic(CamelModel):
    id: str
    title: str
    citation: Citation
    summary: str
    bullets: List[str]
    eli5_explanation: Optional[str] = None
    tag: Optional[str] = "General"
    read_time: Optional[str] = "2 min read"
    mini_quiz: Optional[MiniQuiz] = None


class FormulaTermBreakdown(CamelModel):
    term: str
    meaning: str


class NoteFormula(CamelModel):
    name: str
    formula: str
    explanation: str
    citation: Citation
    breakdown: Optional[List[FormulaTermBreakdown]] = None


class NoteChecklistItem(CamelModel):
    id: str
    text: str
    done: bool = False
    citation: Citation


class LectureNotes(CamelModel):
    overview: str
    key_takeaways: List[str]
    topics: List[NoteTopic]
    formulas: List[NoteFormula] = Field(default_factory=list)
    checklist: List[NoteChecklistItem] = Field(default_factory=list)


class PresentationSlide(CamelModel):
    id: str
    slide_number: int
    title: str
    subtitle: Optional[str] = None
    bullets: List[str]
    key_takeaway: str
    timestamp_ref: Optional[str] = None
    citation: Optional[Citation] = None
    speaker_notes: str = ""
    layout: Optional[Literal["title", "standard", "split", "highlight"]] = "standard"


class RecommendedVideo(CamelModel):
    id: str
    title: str
    channel: str
    url: str
    thumbnail_url: str
    duration: str
    platform: VideoPlatform
    description: str
    topics: List[str]
    relevance_score: int


class QuizQuestion(CamelModel):
    id: str
    question: str
    options: List[str]
    correct_answer: int
    explanation: str
    citation: Citation


class Lecture(CamelModel):
    id: str
    title: str
    course_code: str
    instructor: str
    type: LectureType
    media_url: Optional[str] = None
    duration: Optional[float] = None
    page_count: Optional[int] = None
    created_at: str
    file_size: str
    status: JobStatusEnum = "ready"
    source_url: Optional[str] = None
    is_demo: bool = False
    transcript: Optional[List[TranscriptSegment]] = None
    slides: Optional[List[SlidePage]] = None
    chunks: List[Chunk] = Field(default_factory=list)
    notes: LectureNotes
    presentation_slides: List[PresentationSlide] = Field(default_factory=list)
    recommended_videos: List[RecommendedVideo] = Field(default_factory=list)
    quiz: List[QuizQuestion] = Field(default_factory=list)


class IngestionJob(CamelModel):
    id: str
    lecture_id: str
    status: JobStatusEnum
    progress_percent: int
    message: str
    created_at: str
    updated_at: str
    error: Optional[str] = None


class UploadAcceptedResponse(CamelModel):
    success: bool = True
    job_id: str
    lecture_id: str
    filename: Optional[str] = None
    url: Optional[str] = None
    message: str


class UploadLinkRequest(CamelModel):
    url: str


class AskQuestionRequest(CamelModel):
    lecture_id: str
    question: str = Field(min_length=1, max_length=2000)


class RetrievedChunk(CamelModel):
    chunk: Chunk
    score: float


class ChatMessage(CamelModel):
    id: str
    role: Literal["user", "assistant"]
    content: str
    timestamp: str
    citations: List[Citation] = Field(default_factory=list)
    retrieved_chunks: List[RetrievedChunk] = Field(default_factory=list)
    not_enough_info: bool = False


class UpdateSlidesRequest(CamelModel):
    slides: List[PresentationSlide]


class UserProgress(CamelModel):
    understood_topics: Dict[str, bool] = Field(default_factory=dict)
    margin_notes: Dict[str, str] = Field(default_factory=dict)
    checklist_state: Dict[str, bool] = Field(default_factory=dict)
    mini_quiz_answers: Dict[str, int] = Field(default_factory=dict)
    quiz_answers: Dict[str, int] = Field(default_factory=dict)
    quiz_completed: bool = False
    quiz_score: Optional[int] = None


class SearchResultResponse(CamelModel):
    lecture_id: str
    query: str
    results: List[RetrievedChunk]


class HealthResponse(CamelModel):
    status: str
    app: str
    version: str
    environment: str
    ai_mode: str
    lecture_count: int
    indexed_chunks: int
    timestamp: str
