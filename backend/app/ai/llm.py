from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import httpx

from ..config import settings

logger = logging.getLogger(__name__)


class LLMClient:
    """
    Lightweight REST client for optional Google Gemini or OpenAI integration.
    Returns None cleanly when no API key is configured or if the remote call fails,
    allowing the local extractive pipeline to take over seamlessly.
    """

    @staticmethod
    def is_configured() -> bool:
        return bool(settings.gemini_api_key.strip() or settings.openai_api_key.strip())

    @staticmethod
    def generate_text(system_prompt: str, user_prompt: str, max_tokens: int = 900) -> Optional[str]:
        if settings.gemini_api_key.strip():
            return LLMClient._call_gemini(system_prompt, user_prompt, max_tokens)
        if settings.openai_api_key.strip():
            return LLMClient._call_openai(system_prompt, user_prompt, max_tokens)
        return None

    @staticmethod
    def _call_gemini(system_prompt: str, user_prompt: str, max_tokens: int) -> Optional[str]:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.gemini_model}:generateContent"
        )
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": max_tokens},
        }
        try:
            with httpx.Client(timeout=20.0) as client:
                resp = client.post(url, params={"key": settings.gemini_api_key.strip()}, json=payload)
                resp.raise_for_status()
                data = resp.json()
                return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception as exc:
            logger.warning("Gemini request failed, falling back to local engine: %s", exc)
            return None

    @staticmethod
    def _call_openai(system_prompt: str, user_prompt: str, max_tokens: int) -> Optional[str]:
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {settings.openai_api_key.strip()}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": settings.openai_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
            "max_tokens": max_tokens,
        }
        try:
            with httpx.Client(timeout=20.0) as client:
                resp = client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                return data["choices"][0]["message"]["content"].strip()
        except Exception as exc:
            logger.warning("OpenAI request failed, falling back to local engine: %s", exc)
            return None

    @staticmethod
    def transcribe_audio_openai(file_path: Path) -> Optional[dict]:
        """Optional Whisper transcription when OPENAI_API_KEY is configured."""
        if not settings.openai_api_key.strip():
            return None
        url = "https://api.openai.com/v1/audio/transcriptions"
        headers = {"Authorization": f"Bearer {settings.openai_api_key.strip()}"}
        try:
            with open(file_path, "rb") as fh, httpx.Client(timeout=120.0) as client:
                files = {"file": (file_path.name, fh, "application/octet-stream")}
                data = {"model": "whisper-1", "response_format": "verbose_json"}
                resp = client.post(url, headers=headers, files=files, data=data)
                resp.raise_for_status()
                return resp.json()
        except Exception as exc:
            logger.warning("Whisper transcription failed, using placeholder segments: %s", exc)
            return None
