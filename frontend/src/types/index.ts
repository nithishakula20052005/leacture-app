export type LectureType = 'audio' | 'video' | 'pdf';

export type JobStatus =
  | 'idle'
  | 'uploading'
  | 'parsing'
  | 'transcribing'
  | 'chunking'
  | 'vector_indexing'
  | 'ready'
  | 'error';

export interface TranscriptSegment {
  id: string;
  startTime: number;
  endTime: number;
  speaker?: string;
  text: string;
}

export interface SlidePage {
  pageNumber: number;
  title: string;
  extractedText: string;
  hasOcr: boolean;
  thumbnailColor?: string;
  bullets: string[];
}

export interface Chunk {
  id: string;
  lectureId: string;
  sourceType: LectureType;
  locationType: 'timestamp' | 'page';
  startTime?: number;
  endTime?: number;
  pageNumber?: number;
  text: string;
  tokens: number;
  embeddingDim?: number;
}

export interface Citation {
  type: 'timestamp' | 'page';
  value: number;
  label: string;
  chunkId?: string;
  snippet?: string;
}

export interface RetrievedChunk {
  chunk: Chunk;
  score: number;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  citations?: Citation[];
  retrievedChunks?: RetrievedChunk[];
  notEnoughInfo?: boolean;
}

export interface MiniQuiz {
  question: string;
  options: string[];
  answer: number;
  explanation: string;
}

export interface NoteTopic {
  id: string;
  title: string;
  citation: Citation;
  summary: string;
  bullets: string[];
  eli5Explanation?: string;
  tag?: string;
  readTime?: string;
  miniQuiz?: MiniQuiz;
}

export interface FormulaTermBreakdown {
  term: string;
  meaning: string;
}

export interface NoteFormula {
  name: string;
  formula: string;
  explanation: string;
  citation: Citation;
  breakdown?: FormulaTermBreakdown[];
}

export interface NoteChecklistItem {
  id: string;
  text: string;
  done: boolean;
  citation: Citation;
}

export interface LectureNotes {
  overview: string;
  keyTakeaways: string[];
  topics: NoteTopic[];
  formulas?: NoteFormula[];
  checklist: NoteChecklistItem[];
}

export interface PresentationSlide {
  id: string;
  slideNumber: number;
  title: string;
  subtitle?: string;
  bullets: string[];
  keyTakeaway: string;
  timestampRef?: string;
  citation?: Citation;
  speakerNotes: string;
  layout?: 'title' | 'standard' | 'split' | 'highlight';
}

export interface RecommendedVideo {
  id: string;
  title: string;
  channel: string;
  url: string;
  thumbnailUrl: string;
  duration: string;
  platform: 'YouTube' | 'MIT OCW' | 'Stanford' | 'Coursera';
  description: string;
  topics: string[];
  relevanceScore: number;
}

export interface QuizQuestion {
  id: string;
  question: string;
  options: string[];
  correctAnswer: number;
  explanation: string;
  citation: Citation;
}

export interface Lecture {
  id: string;
  title: string;
  courseCode: string;
  instructor: string;
  type: LectureType;
  mediaUrl?: string;
  sourceUrl?: string;
  duration?: number;
  pageCount?: number;
  createdAt: string;
  fileSize: string;
  status: JobStatus;
  isDemo?: boolean;
  transcript?: TranscriptSegment[];
  slides?: SlidePage[];
  chunks: Chunk[];
  notes: LectureNotes;
  presentationSlides: PresentationSlide[];
  recommendedVideos: RecommendedVideo[];
  quiz: QuizQuestion[];
}

export interface IngestionJob {
  id: string;
  lectureId: string;
  status: JobStatus;
  progressPercent: number;
  message: string;
  createdAt: string;
  updatedAt: string;
  error?: string;
}

export interface UserProgress {
  understoodTopics: Record<string, boolean>;
  marginNotes: Record<string, string>;
  checklistState: Record<string, boolean>;
  miniQuizAnswers: Record<string, number>;
  quizAnswers: Record<string, number>;
  quizCompleted: boolean;
  quizScore?: number | null;
}

export interface HealthResponse {
  status: string;
  app: string;
  version: string;
  environment: string;
  aiMode: string;
  lectureCount: number;
  indexedChunks: number;
  timestamp: string;
}
