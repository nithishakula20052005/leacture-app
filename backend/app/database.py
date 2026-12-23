from __future__ import annotations

import json
import os
import sqlite3
import threading
from pathlib import Path
from typing import List, Optional

from .config import settings
from .models import ChatMessage, IngestionJob, Lecture, UserProgress
from .vector_store import vector_store


class Database:
    """Thread-safe SQLite storage for lectures, ingestion jobs, chat history, and study progress."""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = Path(db_path) if db_path else settings.resolved_db_path()
        os.makedirs(self.db_path.parent, exist_ok=True)
        self._lock = threading.RLock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_db(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS lectures (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    course_code TEXT NOT NULL,
                    instructor TEXT NOT NULL,
                    type TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    is_demo INTEGER NOT NULL DEFAULT 0,
                    data_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY,
                    lecture_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    progress_percent INTEGER NOT NULL,
                    message TEXT NOT NULL,
                    error TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS chat_messages (
                    id TEXT PRIMARY KEY,
                    lecture_id TEXT NOT NULL,
                    seq INTEGER NOT NULL,
                    data_json TEXT NOT NULL,
                    FOREIGN KEY (lecture_id) REFERENCES lectures(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_chat_lecture_seq
                    ON chat_messages(lecture_id, seq);

                CREATE TABLE IF NOT EXISTS user_progress (
                    lecture_id TEXT PRIMARY KEY,
                    data_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                    FOREIGN KEY (lecture_id) REFERENCES lectures(id) ON DELETE CASCADE
                );
                """
            )
            conn.commit()

    # Lectures
    def save_lecture(self, lecture: Lecture) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO lectures (id, title, course_code, instructor, type, created_at, is_demo, data_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    title=excluded.title,
                    course_code=excluded.course_code,
                    instructor=excluded.instructor,
                    type=excluded.type,
                    data_json=excluded.data_json
                """,
                (
                    lecture.id,
                    lecture.title,
                    lecture.course_code,
                    lecture.instructor,
                    lecture.type,
                    lecture.created_at,
                    1 if lecture.is_demo else 0,
                    lecture.model_dump_json(),
                ),
            )
            conn.commit()
        vector_store.index_chunks(lecture.id, lecture.chunks)

    def get_all_lectures(self) -> List[Lecture]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT data_json FROM lectures ORDER BY is_demo ASC, created_at DESC"
            ).fetchall()
            return [Lecture.model_validate_json(row["data_json"]) for row in rows]

    def get_lecture(self, lecture_id: str) -> Optional[Lecture]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT data_json FROM lectures WHERE id = ?", (lecture_id,)
            ).fetchone()
            if not row:
                return None
            return Lecture.model_validate_json(row["data_json"])

    def delete_lecture(self, lecture_id: str) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM lectures WHERE id = ?", (lecture_id,))
            conn.execute("DELETE FROM jobs WHERE lecture_id = ?", (lecture_id,))
            conn.commit()
            deleted = cur.rowcount > 0
        if deleted:
            vector_store.remove_lecture(lecture_id)
        return deleted

    def reindex_all_lectures(self) -> int:
        lectures = self.get_all_lectures()
        for lec in lectures:
            vector_store.index_chunks(lec.id, lec.chunks)
        return len(lectures)

    # Jobs
    def save_job(self, job: IngestionJob) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO jobs (id, lecture_id, status, progress_percent, message, error, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    status=excluded.status,
                    progress_percent=excluded.progress_percent,
                    message=excluded.message,
                    error=excluded.error,
                    updated_at=excluded.updated_at
                """,
                (
                    job.id,
                    job.lecture_id,
                    job.status,
                    job.progress_percent,
                    job.message,
                    job.error,
                    job.created_at,
                    job.updated_at,
                ),
            )
            conn.commit()

    def get_job(self, job_id: str) -> Optional[IngestionJob]:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
            if not row:
                return None
            return IngestionJob(
                id=row["id"],
                lecture_id=row["lecture_id"],
                status=row["status"],
                progress_percent=row["progress_percent"],
                message=row["message"],
                error=row["error"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )

    # Chat history
    def append_chat_message(self, lecture_id: str, message: ChatMessage) -> None:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT COALESCE(MAX(seq), 0) AS max_seq FROM chat_messages WHERE lecture_id = ?",
                (lecture_id,),
            ).fetchone()
            next_seq = int(row["max_seq"]) + 1
            conn.execute(
                "INSERT INTO chat_messages (id, lecture_id, seq, data_json) VALUES (?, ?, ?, ?)",
                (message.id, lecture_id, next_seq, message.model_dump_json()),
            )
            conn.commit()

    def get_chat_history(self, lecture_id: str) -> List[ChatMessage]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT data_json FROM chat_messages WHERE lecture_id = ? ORDER BY seq ASC",
                (lecture_id,),
            ).fetchall()
            return [ChatMessage.model_validate_json(row["data_json"]) for row in rows]

    def clear_chat_history(self, lecture_id: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM chat_messages WHERE lecture_id = ?", (lecture_id,))
            conn.commit()

    # User progress (understood topics, margin notes, checklist, quiz state)
    def get_progress(self, lecture_id: str) -> UserProgress:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT data_json FROM user_progress WHERE lecture_id = ?", (lecture_id,)
            ).fetchone()
            if not row:
                return UserProgress()
            return UserProgress.model_validate_json(row["data_json"])

    def save_progress(self, lecture_id: str, progress: UserProgress) -> UserProgress:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO user_progress (lecture_id, data_json, updated_at)
                VALUES (?, ?, datetime('now'))
                ON CONFLICT(lecture_id) DO UPDATE SET
                    data_json=excluded.data_json,
                    updated_at=datetime('now')
                """,
                (lecture_id, json.dumps(progress.model_dump())),
            )
            conn.commit()
        return progress


db = Database()
