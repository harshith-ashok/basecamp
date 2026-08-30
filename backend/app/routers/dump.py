import mimetypes
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, Form, HTTPException, Request, UploadFile
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.agents.dump_categorizer import suggest_subject
from app.db import get_session
from app.models import DumpQueueItem
from app.models import Settings as SettingsRow
from app.ollama_client import describe_image
from app.vault_client import VaultClient, VaultUnreachableError

router = APIRouter(prefix="/api/dump", tags=["dump"])

UPLOADS_DIR = Path(__file__).resolve().parent.parent.parent / "uploads" / "dump"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)


def get_vault_client(request: Request) -> VaultClient:
    return request.app.state.vault_client


@router.get("")
async def list_dump_items(session: AsyncSession = Depends(get_session)):
    result = await session.exec(select(DumpQueueItem).order_by(DumpQueueItem.created_at.desc()))
    return result.all()


@router.post("")
async def create_dump_item(
    request: Request,
    text: str | None = Form(None),
    file: UploadFile | None = None,
    session: AsyncSession = Depends(get_session),
):
    if not text and not file:
        raise HTTPException(status_code=400, detail="Provide either text or a file.")

    image_bytes: bytes | None = None
    if file:
        content_type = "image" if (file.content_type or "").startswith("image/") else "pdf"
        ext = Path(file.filename or "").suffix or mimetypes.guess_extension(file.content_type or "") or ""
        file_bytes = await file.read()
        if content_type == "image":
            image_bytes = file_bytes
        dest = UPLOADS_DIR / f"{uuid4().hex}{ext}"
        dest.write_bytes(file_bytes)
        content_value = f"/uploads/dump/{dest.name}"
    else:
        content_type = "text"
        content_value = text

    row = DumpQueueItem(content_type=content_type, content=content_value, status="pending")
    session.add(row)
    await session.commit()
    await session.refresh(row)

    # AI categorization: text goes straight to suggest_subject; images get
    # an OCR/description pass first (Phase 6 addendum) and then the same
    # pipeline. PDFs still have no categorization step — see the Phase 6
    # scope note in CLAUDE.md. Best-effort throughout: a failure here
    # (Ollama down, MCP handshake failed, ...) shouldn't block the item
    # from being queued — the user can still pick a subject manually.
    categorizable_text: str | None = text if content_type == "text" else None
    if content_type == "image" and image_bytes:
        try:
            settings_row = (await session.exec(select(SettingsRow))).first()
            vision_model = settings_row.vision_model if settings_row else None
            categorizable_text = await describe_image(image_bytes, model=vision_model)
        except Exception:
            categorizable_text = None

    if categorizable_text:
        client = get_vault_client(request)
        try:
            settings_row = (await session.exec(select(SettingsRow))).first()
            model_name = settings_row.ollama_model if settings_row else None
            scope_path = settings_row.vault_folder_path if settings_row else ""
            row.suggested_subject = await suggest_subject(
                client, categorizable_text, model_name=model_name, scope_path=scope_path
            )
            session.add(row)
            await session.commit()
            await session.refresh(row)
        except Exception:
            pass

    return row


@router.post("/{item_id}/confirm")
async def confirm_dump_item(item_id: int, body: dict, request: Request, session: AsyncSession = Depends(get_session)):
    row = await session.get(DumpQueueItem, item_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Item not found")
    subject = body.get("subject")
    if not subject:
        raise HTTPException(status_code=400, detail="subject is required")

    client = get_vault_client(request)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    try:
        if row.content_type == "text":
            vault_path = f"{subject}/dump-{timestamp}.md"
            note_content = f"---\ntags: [{subject}]\n---\n\n{row.content}\n"
            await client.write_note(vault_path, note_content)
        else:
            local_path = UPLOADS_DIR / Path(row.content).name
            data = local_path.read_bytes()
            vault_path = f"{subject}/dump-{timestamp}{local_path.suffix}"
            media_type = mimetypes.guess_type(vault_path)[0] or "application/octet-stream"
            await client.write_binary(vault_path, data, media_type)
    except VaultUnreachableError as exc:
        raise HTTPException(status_code=503, detail=f"Vault unreachable: {exc}") from exc

    row.status = "confirmed"
    row.confirmed_subject = subject
    row.vault_path = vault_path
    row.synced = True
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row


@router.post("/{item_id}/reject")
async def reject_dump_item(item_id: int, session: AsyncSession = Depends(get_session)):
    row = await session.get(DumpQueueItem, item_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Item not found")
    row.status = "rejected"
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row
