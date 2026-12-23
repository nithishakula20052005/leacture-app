import {
  ChatMessage,
  HealthResponse,
  IngestionJob,
  Lecture,
  PresentationSlide,
  RecommendedVideo,
  RetrievedChunk,
  UserProgress,
} from '../types';

// In production single-container mode or Vite dev proxy, relative '/api' works out of the box.
// Set VITE_API_URL when deploying frontend and backend on separate origins.
const API_BASE = (import.meta.env.VITE_API_URL || '/api').replace(/\/$/, '');

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      if (errBody && typeof errBody.detail === 'string') {
        detail = errBody.detail;
      }
    } catch {
      // Keep default message
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

async function pollJobUntilComplete(
  jobId: string,
  lectureId: string,
  onProgress: (message: string, percent: number) => void,
): Promise<Lecture> {
  const maxAttempts = 120;
  for (let attempt = 0; attempt < maxAttempts; attempt++) {
    const job = await request<IngestionJob>(`/jobs/${jobId}`);
    onProgress(job.message, job.progressPercent);

    if (job.status === 'ready') {
      return request<Lecture>(`/lectures/${lectureId}`);
    }
    if (job.status === 'error') {
      throw new Error(job.error || job.message || 'Lecture processing failed.');
    }
    await new Promise((resolve) => setTimeout(resolve, 400));
  }
  throw new Error('Processing timed out. Please try again.');
}

export const api = {
  getBaseUrl(): string {
    return API_BASE;
  },

  getHealth(): Promise<HealthResponse> {
    return request<HealthResponse>('/health');
  },

  getLectures(): Promise<Lecture[]> {
    return request<Lecture[]>('/lectures');
  },

  getLectureById(id: string): Promise<Lecture> {
    return request<Lecture>(`/lectures/${id}`);
  },

  deleteLecture(id: string): Promise<{ success: boolean; deletedId: string }> {
    return request(`/lectures/${id}`, { method: 'DELETE' });
  },

  async uploadFile(
    file: File,
    onProgress: (message: string, percent: number) => void,
  ): Promise<Lecture> {
    onProgress('Uploading file to LearnEasy server...', 10);
    const formData = new FormData();
    formData.append('file', file);

    const accepted = await request<{ jobId: string; lectureId: string }>('/upload/file', {
      method: 'POST',
      body: formData,
    });

    return pollJobUntilComplete(accepted.jobId, accepted.lectureId, onProgress);
  },

  async uploadLink(
    url: string,
    onProgress: (message: string, percent: number) => void,
  ): Promise<Lecture> {
    onProgress('Submitting lecture URL...', 10);
    const accepted = await request<{ jobId: string; lectureId: string }>('/upload/link', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url }),
    });

    return pollJobUntilComplete(accepted.jobId, accepted.lectureId, onProgress);
  },

  saveSlides(lectureId: string, slides: PresentationSlide[]): Promise<Lecture> {
    return request<Lecture>(`/lectures/${lectureId}/slides`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ slides }),
    });
  },

  getPptxDownloadUrl(lectureId: string, theme: string = 'indigo'): string {
    return `${API_BASE}/lectures/${encodeURIComponent(lectureId)}/export/pptx?theme=${encodeURIComponent(theme)}`;
  },

  getNotesDownloadUrl(lectureId: string): string {
    return `${API_BASE}/lectures/${encodeURIComponent(lectureId)}/export/notes`;
  },

  searchLecture(lectureId: string, query: string): Promise<{ results: RetrievedChunk[] }> {
    return request(`/lectures/${lectureId}/search?q=${encodeURIComponent(query)}`);
  },

  askQuestion(lectureId: string, question: string): Promise<ChatMessage> {
    return request<ChatMessage>('/rag/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ lectureId, question }),
    });
  },

  getChatHistory(lectureId: string): Promise<ChatMessage[]> {
    return request<ChatMessage[]>(`/lectures/${lectureId}/chat`);
  },

  clearChatHistory(lectureId: string): Promise<{ success: boolean }> {
    return request(`/lectures/${lectureId}/chat`, { method: 'DELETE' });
  },

  getProgress(lectureId: string): Promise<UserProgress> {
    return request<UserProgress>(`/lectures/${lectureId}/progress`);
  },

  saveProgress(lectureId: string, progress: UserProgress): Promise<UserProgress> {
    return request<UserProgress>(`/lectures/${lectureId}/progress`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(progress),
    });
  },

  getRecommendedVideos(lectureId?: string, query?: string): Promise<RecommendedVideo[]> {
    const params = new URLSearchParams();
    if (lectureId) params.set('lecture_id', lectureId);
    if (query) params.set('query', query);
    return request<RecommendedVideo[]>(`/videos/recommend?${params.toString()}`);
  },
};
