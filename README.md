# LearnEasy — AI Lecture Study Platform

Upload a lecture recording, PDF slide deck, transcript (`.srt`, `.vtt`, `.txt`, `.md`), or video URL to generate:

- **Interactive Notes** with ELI5 analogies, mini-quizzes, formula variable explorer, personal margin notes, mastery progress bar, checklist, and Markdown export.
- **Lecture PPT Generator** with 16:9 interactive slides, 4 themes, fullscreen presenter mode, speaker notes, custom slide editor, and **real `.pptx` PowerPoint download** (plus HTML & Markdown export).
- **AI Assistant** with citation-backed RAG answers, clickable timestamps/slide references, expandable matched passages, persistent chat history, and automatic refusal when the lecture lacks evidence.
- **Quiz & Review** with instant feedback, verifiable source citations, persisted scores, and retake support.
- **Similar Videos** with curated links from YouTube, MIT OCW, Stanford, and Coursera plus topic search.

## Architecture

```text
React + Vite + Tailwind (frontend)
        │  REST API (/api/*)
FastAPI Backend (backend/app)
  ├── Ingestion & Parsing (PDF via pypdf, SRT/VTT/TXT, Audio/Video, URL oEmbed)
  ├── Overlapping Chunker (preserves timestamps & page IDs)
  ├── Deterministic Vector Index (BLAKE2b signed hashing + IDF cosine + keyword overlap)
  ├── RAG Engine (optional Gemini / OpenAI + zero-cost local extractive mode)
  ├── PPTX & Markdown Exporters (python-pptx)
  └── SQLite (WAL mode) — lectures, background jobs, chat history, study progress
```

## Quick Start (Local Development)

1. **Copy environment template** (optional — works with zero API keys):
   ```bash
   cp .env.example .env
   ```

2. **Backend**:
   ```bash
   cd backend
   pip install -r requirements.txt
   python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
   ```

3. **Frontend** (new terminal):
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   Open `http://localhost:5173`. Vite proxies `/api` to `http://127.0.0.1:8000`.

On Windows, you can also run `./start.ps1`.

## Deploy with Docker (Single Container)

```bash
docker compose up --build -d
```

Open `http://localhost:8000`. The FastAPI server serves both the REST API and the production-built React SPA, persisting SQLite data and uploads in the `learneasy_data` Docker volume.

## Deploy to Render

This repo includes [render.yaml](render.yaml) for one-click Blueprint deployment using the multi-stage [Dockerfile](Dockerfile). Optional environment variables:
- `GEMINI_API_KEY` — enables Gemini-powered RAG answers.
- `OPENAI_API_KEY` — enables OpenAI GPT answers and Whisper audio transcription.

## Running Tests

```bash
cd backend
python -m pytest -v
```

```bash
cd frontend
npm run build
```

## Key API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Service health, AI mode, lecture & chunk counts |
| `GET` | `/api/lectures` | List all lectures |
| `GET` | `/api/lectures/{id}` | Retrieve a single lecture |
| `DELETE` | `/api/lectures/{id}` | Delete a lecture and uploaded media |
| `PATCH` | `/api/lectures/{id}/slides` | Save edited/added/deleted PPT slides |
| `GET` | `/api/lectures/{id}/export/pptx?theme=indigo` | Download styled PowerPoint (`.pptx`) |
| `GET` | `/api/lectures/{id}/export/notes` | Download Markdown notes (`.md`) |
| `POST` | `/api/upload/file` | Upload PDF/audio/video/transcript (background job) |
| `POST` | `/api/upload/link` | Ingest public lecture URL (background job) |
| `GET` | `/api/jobs/{job_id}` | Poll ingestion progress |
| `GET` | `/api/lectures/{id}/search?q=...` | Timestamp/page-aware vector search |
| `POST` | `/api/rag/ask` | Cited AI Assistant Q&A (persists chat) |
| `GET/DELETE` | `/api/lectures/{id}/chat` | Load or clear chat history |
| `GET/PUT` | `/api/lectures/{id}/progress` | Load or save notes/checklist/quiz progress |
| `GET` | `/api/videos/recommend` | Fetch related educational video links |
