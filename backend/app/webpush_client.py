"""Wraps Web Push delivery via VAPID.

This is a third module (alongside vault_client.py and ollama_client.py)
allowed to know an external service's shape — see CLAUDE.md Conventions.
Push delivery (pywebpush, backed by `requests`) is synchronous, so it's
offloaded to a thread rather than blocking the event loop.
"""

from __future__ import annotations

import asyncio
import json

from pywebpush import WebPushException, webpush

from app.config import settings


def _send_sync(subscription: dict, title: str, message: str) -> bool:
    try:
        webpush(
            subscription_info=subscription,
            data=json.dumps({"title": title, "body": message}),
            vapid_private_key=settings.vapid_private_key,
            vapid_claims={"sub": settings.vapid_subject},
        )
        return True
    except WebPushException:
        return False


async def send_push(subscription: dict, title: str, message: str) -> bool:
    """`subscription`: {"endpoint": ..., "keys": {"p256dh": ..., "auth": ...}}.
    Returns True on success, False on any delivery failure (dead
    subscription, network error, ...)."""
    return await asyncio.to_thread(_send_sync, subscription, title, message)
