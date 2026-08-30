"""Builds the subscribable .ics feed from vault notes carrying a `due:`
frontmatter field (same convention as the Eisenhower Matrix, Phase 4)."""

from __future__ import annotations

import asyncio
from datetime import date, datetime

from icalendar import Calendar, Event

from app.vault_client import VaultClient


async def build_calendar(client: VaultClient) -> tuple[bytes, int]:
    paths = await client.find_notes_with_frontmatter_field("due")
    notes = await asyncio.gather(*(client.get_note(p) for p in paths), return_exceptions=True)

    cal = Calendar()
    cal.add("prodid", "-//Basecamp//Vault Dashboard//EN")
    cal.add("version", "2.0")
    cal.add("x-wr-calname", "Vault deadlines")

    count = 0
    for path, note in zip(paths, notes):
        if isinstance(note, BaseException):
            continue
        frontmatter = note.get("frontmatter", {})
        due_raw = frontmatter.get("due")
        try:
            due = date.fromisoformat(str(due_raw)[:10])
        except (TypeError, ValueError):
            continue

        event = Event()
        title = path.rsplit("/", 1)[-1].removesuffix(".md")
        event.add("summary", title)
        event.add("dtstart", due)
        event.add("dtend", due)
        event.add("uid", f"{path}@basecamp.local")
        event.add("dtstamp", datetime.now())
        weight = frontmatter.get("weight")
        if weight is not None:
            event.add("description", f"weight: {weight}")
        cal.add_component(event)
        count += 1

    return cal.to_ical(), count
