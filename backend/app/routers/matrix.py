import asyncio
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlmodel import delete as sql_delete
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.db import get_session
from app.models import MatrixOverride
from app.vault_client import VaultClient, VaultUnreachableError

router = APIRouter(prefix="/api/matrix", tags=["matrix"])

# See CLAUDE.md Phase 4 for the frontmatter convention and why these are
# constants rather than user settings (not yet exposed anywhere).
URGENT_WITHIN_DAYS = 3
IMPORTANT_WEIGHT_THRESHOLD = 6
DEFAULT_WEIGHT = 5

QUADRANTS = ("q1", "q2", "q3", "q4")


def get_vault_client(request: Request) -> VaultClient:
    return request.app.state.vault_client


def parse_due(raw: object) -> date | None:
    if not raw:
        return None
    text = str(raw)[:10]  # tolerate a full ISO datetime, keep just the date part
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def compute_quadrant(due: date | None, weight: int) -> str:
    urgent = due is not None and (due - date.today()).days <= URGENT_WITHIN_DAYS
    important = weight >= IMPORTANT_WEIGHT_THRESHOLD
    if urgent and important:
        return "q1"
    if important:
        return "q2"
    if urgent:
        return "q3"
    return "q4"


@router.get("/tasks")
async def get_tasks(request: Request, session: AsyncSession = Depends(get_session)):
    client = get_vault_client(request)
    try:
        paths = await client.find_notes_with_frontmatter_field("due")
        notes = await asyncio.gather(*(client.get_note(p) for p in paths), return_exceptions=True)
    except VaultUnreachableError as exc:
        raise HTTPException(status_code=503, detail=f"Vault unreachable: {exc}") from exc

    overrides = {row.task_ref: row for row in (await session.exec(select(MatrixOverride))).all()}

    tasks = []
    for path, note in zip(paths, notes):
        if isinstance(note, BaseException):
            continue  # note vanished between the search and the fetch — skip it

        frontmatter = note.get("frontmatter", {})
        due = parse_due(frontmatter.get("due"))
        try:
            weight = int(frontmatter.get("weight", DEFAULT_WEIGHT))
        except (TypeError, ValueError):
            weight = DEFAULT_WEIGHT

        override = overrides.get(path)
        tasks.append(
            {
                "path": path,
                "title": path.rsplit("/", 1)[-1].removesuffix(".md"),
                "due": frontmatter.get("due"),
                "weight": weight,
                "tags": note.get("tags", []),
                "quadrant": override.quadrant if override else compute_quadrant(due, weight),
                "position": override.position if override else 0,
                "overridden": override is not None,
            }
        )

    tasks.sort(key=lambda t: (t["quadrant"], t["position"], t["title"]))
    return tasks


@router.put("/overrides")
async def save_overrides(overrides: list[dict], session: AsyncSession = Depends(get_session)):
    task_refs = [o["task_ref"] for o in overrides]
    if task_refs:
        await session.exec(sql_delete(MatrixOverride).where(MatrixOverride.task_ref.in_(task_refs)))  # type: ignore[attr-defined]

    rows = [
        MatrixOverride(task_ref=o["task_ref"], quadrant=o["quadrant"], position=o["position"])
        for o in overrides
        if o["quadrant"] in QUADRANTS
    ]
    session.add_all(rows)
    await session.commit()
    return {"status": "ok"}
