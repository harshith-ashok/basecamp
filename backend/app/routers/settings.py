from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.agents.master_note_generator import MasterNoteGenerationError, generate_master_note
from app.db import get_session
from app.models import Settings as SettingsRow
from app.ollama_client import list_models, list_vision_models
from app.vault_client import VaultClient, VaultNotFoundError, VaultUnreachableError

router = APIRouter(prefix="/api/settings", tags=["settings"])

UPLOADS_DIR = Path(__file__).resolve().parent.parent.parent / "uploads"
UPLOADS_DIR.mkdir(exist_ok=True)

ALLOWED_IMAGE_TYPES = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}


async def _get_or_create_settings(session: AsyncSession) -> SettingsRow:
    result = await session.exec(select(SettingsRow))
    row = result.first()
    if row is None:
        row = SettingsRow()
        session.add(row)
        await session.commit()
        await session.refresh(row)
    return row


@router.get("")
async def get_settings(session: AsyncSession = Depends(get_session)):
    return await _get_or_create_settings(session)


async def _validate_vault_folder(client: VaultClient, candidate: str) -> None:
    """Raises a 400 with a specific correction hint if `candidate` doesn't
    resolve to a real vault folder — this field is easy to get wrong in
    exactly one way: pasting the full filesystem path (including the
    vault's own container folder) instead of a path relative to the vault
    root the Local REST API plugin already scopes to. Confirmed against a
    real user mistake, not a hypothetical."""
    if not candidate:
        return
    try:
        await client.list_directory(candidate, scoped=False)
        return
    except VaultNotFoundError:
        pass
    except VaultUnreachableError as exc:
        raise HTTPException(status_code=503, detail=f"Vault unreachable: {exc}") from exc

    # Try progressively shorter suffixes of the candidate — catches "pasted
    # the whole filesystem path" (e.g. ".../YourVault/year-3" when the vault
    # root already means "inside YourVault", so only "year-3" is valid).
    segments = [s for s in candidate.split("/") if s]
    for i in range(1, len(segments)):
        suffix = "/".join(segments[i:])
        try:
            await client.list_directory(suffix, scoped=False)
        except VaultNotFoundError:
            continue
        except VaultUnreachableError as exc:
            raise HTTPException(status_code=503, detail=f"Vault unreachable: {exc}") from exc
        raise HTTPException(
            status_code=400,
            detail=(
                f"{candidate!r} doesn't exist in your vault. It looks like you pasted a full "
                f"filesystem path — this field wants a path relative to your vault's root "
                f"instead (the Obsidian plugin already knows where your vault lives on disk). "
                f"Try {suffix!r}."
            ),
        )

    raise HTTPException(
        status_code=400,
        detail=(
            f"{candidate!r} doesn't exist in your vault. This should be a path relative to "
            "your vault's root — e.g. 'year-3' — not a filesystem path."
        ),
    )


@router.patch("")
async def update_settings(patch: dict, request: Request, session: AsyncSession = Depends(get_session)):
    client: VaultClient = request.app.state.vault_client

    if "vault_folder_path" in patch:
        candidate = (patch["vault_folder_path"] or "").strip().strip("/")
        await _validate_vault_folder(client, candidate)
        patch = {**patch, "vault_folder_path": candidate}

    row = await _get_or_create_settings(session)
    allowed_fields = {
        "vault_folder_path",
        "master_note_path",
        "semester",
        "year",
        "quiet_hours_start",
        "quiet_hours_end",
        "ollama_model",
        "vision_model",
        "nudges_enabled",
    }
    for key, value in patch.items():
        if key in allowed_fields:
            setattr(row, key, value)
    session.add(row)
    await session.commit()
    await session.refresh(row)

    if "vault_folder_path" in patch:
        client.root_path = row.vault_folder_path or ""

    return row


@router.get("/ollama-models")
async def get_ollama_models():
    try:
        return await list_models()
    except Exception:
        return []


@router.get("/vision-models")
async def get_vision_models():
    try:
        return await list_vision_models(cloud_only=True)
    except Exception:
        return []


@router.post("/generate-master-note")
async def generate_master_note_endpoint(
    body: dict,
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    confirm = bool(body.get("confirm", False))
    row = await _get_or_create_settings(session)
    folder = row.vault_folder_path or ""  # real/absolute path — MCP exploration doesn't know about scoping
    target_path = row.master_note_path or "_master.md"  # scope-relative — write_note/get_note auto-scope it

    client: VaultClient = request.app.state.vault_client

    if not confirm:
        try:
            await client.get_note(target_path)
        except VaultNotFoundError:
            pass
        except VaultUnreachableError as exc:
            raise HTTPException(status_code=503, detail=f"Vault unreachable: {exc}") from exc
        else:
            raise HTTPException(
                status_code=409,
                detail=f"A note already exists at {target_path} — resend with confirm=true to overwrite it.",
            )

    try:
        body_md = await generate_master_note(client, folder, model_name=row.ollama_model)
    except MasterNoteGenerationError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except VaultUnreachableError as exc:
        raise HTTPException(status_code=503, detail=f"Vault unreachable: {exc}") from exc

    note_content = f"---\ntags: [moc]\n---\n\n{body_md}\n"
    try:
        await client.write_note(target_path, note_content)
    except VaultUnreachableError as exc:
        raise HTTPException(status_code=503, detail=f"Vault unreachable: {exc}") from exc

    if not row.master_note_path:
        row.master_note_path = target_path
        session.add(row)
        await session.commit()
        await session.refresh(row)

    return {"path": target_path, "content": note_content}


@router.post("/timetable")
async def upload_timetable(file: UploadFile, session: AsyncSession = Depends(get_session)):
    ext = ALLOWED_IMAGE_TYPES.get(file.content_type or "")
    if ext is None:
        raise HTTPException(status_code=400, detail="Unsupported image type — use PNG, JPEG, or WebP.")

    dest = UPLOADS_DIR / f"timetable{ext}"
    dest.write_bytes(await file.read())

    row = await _get_or_create_settings(session)
    row.timetable_image_path = f"/uploads/{dest.name}"
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row
