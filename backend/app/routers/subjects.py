from fastapi import APIRouter, Depends, HTTPException, Request
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.db import get_session
from app.models import Subject
from app.vault_client import VaultClient, VaultUnreachableError

router = APIRouter(prefix="/api/subjects", tags=["subjects"])

# Every non-subject tag actually seen in the vault's own Introduction.md
# convention (see CLAUDE.md) — every note carries `year-3`/`uni` alongside
# its real subject tag, so those two are never subjects themselves.
_IGNORED_TAGS = {"year-3", "uni"}

# Rotating palette for auto-created subjects (no color picker involved, so
# something has to be picked automatically) — pulled from CLAUDE.md's status
# colors plus a few more hues in the same muted-terminal register, distinct
# enough to tell subjects apart at a glance.
_AUTO_PALETTE = [
    "#2A5DB0",  # info
    "#2E7D4F",  # ok
    "#A8710F",  # warning
    "#AE3B34",  # error
    "#6B4FA8",  # violet
    "#0F8B8D",  # teal
    "#B0562A",  # burnt orange
    "#5A6B2A",  # olive
]


def get_vault_client(request: Request) -> VaultClient:
    return request.app.state.vault_client


@router.get("")
async def list_subjects(session: AsyncSession = Depends(get_session)):
    return (await session.exec(select(Subject).order_by(Subject.name))).all()


@router.post("")
async def create_subject(body: dict, session: AsyncSession = Depends(get_session)):
    name = (body.get("name") or "").strip()
    color = body.get("color") or "#6F6C60"
    if not name:
        raise HTTPException(status_code=400, detail="name is required")

    existing = (await session.exec(select(Subject).where(Subject.name == name))).first()
    if existing:
        raise HTTPException(status_code=409, detail="A subject with this name already exists.")

    row = Subject(name=name, color=color)
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row


@router.patch("/{subject_id}")
async def update_subject(subject_id: int, body: dict, session: AsyncSession = Depends(get_session)):
    row = await session.get(Subject, subject_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Subject not found")
    if "color" in body:
        row.color = body["color"]
    if "name" in body and body["name"]:
        row.name = body["name"]
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row


@router.post("/sync-from-tags")
async def sync_from_tags(request: Request, session: AsyncSession = Depends(get_session)):
    """Auto-creates a Subject for every distinct frontmatter tag actually
    used in the vault, skipping `year-3`/`uni` (present on every note by the
    vault's own convention — never a subject themselves) and any tag that
    already has a Subject. Existing subjects/colors are never touched."""
    client = get_vault_client(request)
    try:
        tags = await client.list_frontmatter_tags()
    except VaultUnreachableError as exc:
        raise HTTPException(status_code=503, detail=f"Vault unreachable: {exc}") from exc

    existing = (await session.exec(select(Subject))).all()
    existing_names = {s.name.lower() for s in existing}

    candidates = [t for t in tags if t.lower() not in _IGNORED_TAGS and t.lower() not in existing_names]

    created: list[Subject] = []
    for i, name in enumerate(candidates):
        row = Subject(name=name, color=_AUTO_PALETTE[i % len(_AUTO_PALETTE)])
        session.add(row)
        created.append(row)

    if created:
        await session.commit()
        for row in created:
            await session.refresh(row)

    skipped = sorted(t for t in tags if t.lower() in _IGNORED_TAGS)
    return {"created": created, "skipped_tags": skipped, "already_existed": len(tags) - len(candidates) - len(skipped)}


@router.delete("/{subject_id}")
async def delete_subject(subject_id: int, session: AsyncSession = Depends(get_session)):
    row = await session.get(Subject, subject_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Subject not found")
    await session.delete(row)
    await session.commit()
    return {"status": "ok"}
