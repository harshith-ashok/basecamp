import mimetypes

from fastapi import APIRouter, HTTPException, Request, Response

from app.vault_client import VaultClient, VaultNotFoundError, VaultUnreachableError

router = APIRouter(prefix="/api/vault", tags=["vault"])


def get_vault_client(request: Request) -> VaultClient:
    return request.app.state.vault_client


@router.get("/tree")
async def vault_tree(request: Request, path: str = "", max_depth: int = 6):
    client = get_vault_client(request)
    try:
        return await client.get_tree(path, max_depth=max_depth)
    except VaultNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except VaultUnreachableError as exc:
        raise HTTPException(status_code=503, detail=f"Vault unreachable: {exc}") from exc


@router.get("/note")
async def vault_note(request: Request, path: str):
    client = get_vault_client(request)
    try:
        return await client.get_note(path)
    except VaultNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except VaultUnreachableError as exc:
        raise HTTPException(status_code=503, detail=f"Vault unreachable: {exc}") from exc


@router.get("/file")
async def vault_file(request: Request, path: str):
    client = get_vault_client(request)
    try:
        raw = await client.get_raw(path)
    except VaultNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except VaultUnreachableError as exc:
        raise HTTPException(status_code=503, detail=f"Vault unreachable: {exc}") from exc
    media_type = mimetypes.guess_type(path)[0] or "application/octet-stream"
    return Response(content=raw, media_type=media_type)


@router.get("/excalidraw")
async def vault_excalidraw(request: Request, path: str):
    client = get_vault_client(request)
    try:
        scene = await client.get_excalidraw_scene(path)
    except VaultNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except VaultUnreachableError as exc:
        raise HTTPException(status_code=503, detail=f"Vault unreachable: {exc}") from exc
    if scene is None:
        raise HTTPException(status_code=422, detail="Not an Excalidraw note, or its scene data couldn't be parsed.")
    return scene


@router.delete("/note")
async def delete_vault_note(request: Request, path: str):
    client = get_vault_client(request)
    try:
        await client.delete_note(path)
    except VaultNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except VaultUnreachableError as exc:
        raise HTTPException(status_code=503, detail=f"Vault unreachable: {exc}") from exc
    return {"status": "ok"}


@router.post("/open")
async def vault_open(request: Request, path: str):
    client = get_vault_client(request)
    try:
        await client.open_in_obsidian(path)
    except VaultNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except VaultUnreachableError as exc:
        raise HTTPException(status_code=503, detail=f"Vault unreachable: {exc}") from exc
    return {"status": "ok"}
