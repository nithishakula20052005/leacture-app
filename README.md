# LearnEasy — AI Lecture Study Platform

Upload a lecture video/audio, YouTube link, PDF slide deck, or transcript (`.srt`, `.vtt`, `.txt`, `.md`) and get:

- **Interactive Notes**: Topic summaries, ELI5 analogies, mini-quizzes, formula breakdowns, personal margin notes, checklist, and Markdown export.
- **Lecture PPT**: Auto-generated 16:9 slide deck with speaker notes, themes, fullscreen presenter mode, inline slide editing, and `.pptx` PowerPoint download.
- **AI Assistant (RAG)**: Cited Q&A with clickable timestamps/slide references and safe refusal when the lecture lacks evidence.
- **Quiz & Review**: Multiple-choice assessment with cited explanations and persisted progress.
- **Similar Videos**: Curated educational links (YouTube, MIT OCW, Stanford, Coursera) and topic search.

## Repository Structure

```text
├── backend/
│   ├── app/
│   │   ├── ai/            # LLM adapter (Gemini/OpenAI), RAG engine, content generators
│   │   ├── export/        # PowerPoint (.pptx) & Markdown exporters
│   │   ├── ingestion/     # PDF, YouTube transcript, subtitle & text parsers + chunker
│   │   ├── config.py      # Environment & path settings
│   │   ├── database.py    # SQLite (WAL) persistence for lectures, jobs, chat & progress
│   │   ├── jobs.py        # Async background ingestion pipeline
│   │   ├── main.py        # FastAPI routes + static SPA serving
│   │   ├── models.py      # Pydantic schemas (snake_case Python / camelCase JSON)
│   │   ├── seed.py        # Demo lectures (CS 229 & CS 106B)
│   │   └── vector_store.py# Deterministic BLAKE2b + IDF cosine vector index
│   ├── tests/             # Pytest API & pipeline tests
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/    # Navbar, UploadModal, NotesView, PresentationView, ChatView, QuizView, RelatedVideosView
│   │   ├── services/      # Typed REST API client
│   │   ├── types/         # TypeScript interfaces
│   │   └── App.tsx
│   └── package.json
├── Dockerfile             # Multi-stage production build (Node + Python)
├── docker-compose.yml
├── render.yaml            # One-click Render Blueprint deployment
└── .env.example
```

## Quick Start (Local)

Works out-of-the-box with zero API keys (optionally add `GEMINI_API_KEY` or `OPENAI_API_KEY` in `.env` for LLM synthesis & Whisper transcription).

```bash
# 1. Backend
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# 2. Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Deploy

- **Docker**: `docker compose up --build -d` → `http://localhost:8000`
- **Render**: Connect this repository as a Blueprint using `render.yaml`.

## Tests

```bash
cd backend && python -m pytest -v
cd frontend && npm run build
```
