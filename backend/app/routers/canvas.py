from fastapi import APIRouter, HTTPException, Request

from app.excalidraw_writer import build_note_content
from app.vault_client import VaultClient, VaultUnreachableError

router = APIRouter(prefix="/api/canvas", tags=["canvas"])


def get_vault_client(request: Request) -> VaultClient:
    return request.app.state.vault_client


@router.post("/save")
async def save_canvas(body: dict, request: Request):
    name = (body.get("name") or "").strip()
    strokes = body.get("strokes") or []
    if not name:
        raise HTTPException(status_code=400, detail="name is required")
    if not strokes:
        raise HTTPException(status_code=400, detail="Nothing drawn yet.")

    vault_path = name if name.endswith(".md") else f"{name}.md"
    content = build_note_content(strokes)

    client = get_vault_client(request)
    try:
        await client.write_note(vault_path, content)
    except VaultUnreachableError as exc:
        raise HTTPException(status_code=503, detail=f"Vault unreachable: {exc}") from exc

    return {"vault_path": vault_path}
