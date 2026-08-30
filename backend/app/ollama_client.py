"""Wraps local Ollama chat-model creation.

This is the only module (alongside vault_client.py) allowed to know Ollama's
connection shape — see the "Conventions" section of CLAUDE.md.
"""

from __future__ import annotations

import base64

import httpx
from langchain_ollama import ChatOllama

from app.config import settings

# Confirmed fast + accurate for Dump-space image OCR (Phase 6 addendum):
# ~4s vs. ~125s for the local qwen2.5vl:7b on the same real image, at
# comparable transcription quality. User asked to default vision to a
# cloud model specifically, not just whatever's fastest — see CLAUDE.md.
DEFAULT_VISION_MODEL = "gemma4:31b-cloud"


def get_chat_model(model: str | None = None, temperature: float = 0.2) -> ChatOllama:
    return ChatOllama(
        model=model or settings.ollama_model,
        base_url=settings.ollama_url,
        temperature=temperature,
    )


async def list_models() -> list[str]:
    """Real chat-capable model names from the local Ollama instance — for
    the Settings page's model picker, so it never shows fabricated/example
    options, and never lists embedding-only models the agents can't use."""
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(f"{settings.ollama_url}/api/tags")
        resp.raise_for_status()
    return [m["name"] for m in resp.json().get("models", []) if "completion" in m.get("capabilities", [])]


async def list_vision_models(cloud_only: bool = True) -> list[str]:
    """Vision-capable model names — for the Settings page's OCR model
    picker. `cloud_only=True` matches the user's explicit preference to use
    only cloud-based models for vision (local vision inference was ~30x
    slower in testing — see DEFAULT_VISION_MODEL)."""
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(f"{settings.ollama_url}/api/tags")
        resp.raise_for_status()
    return [
        m["name"]
        for m in resp.json().get("models", [])
        if "vision" in m.get("capabilities", []) and (not cloud_only or "cloud" in m["name"])
    ]


async def describe_image(image_bytes: bytes, model: str | None = None) -> str:
    """OCR/description pass for a Dump-space image, via Ollama's vision
    chat API. Feeds into the same `suggest_subject` text-categorization
    pipeline as pasted text — no separate image-categorization logic."""
    b64 = base64.b64encode(image_bytes).decode()
    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(
            f"{settings.ollama_url}/api/chat",
            json={
                "model": model or DEFAULT_VISION_MODEL,
                "messages": [
                    {
                        "role": "user",
                        "content": (
                            "Transcribe any readable text in this image verbatim. If there's "
                            "little or no text, briefly describe what the image shows instead "
                            "(1-2 sentences). Reply with just the transcription/description, "
                            "nothing else."
                        ),
                        "images": [b64],
                    }
                ],
                "stream": False,
            },
        )
        resp.raise_for_status()
    return resp.json()["message"]["content"].strip()
