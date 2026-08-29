from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.db import engine, init_db
from app.models import Settings as SettingsRow
from app.routers import calendar, canvas, dashboard, dump, habits, matrix, notifications, quiz, settings, subjects, vault
from app.scheduler import check_nudges, refresh_calendar_cache
from app.vault_client import VaultClient

UPLOADS_DIR = Path(__file__).resolve().parent.parent / "uploads"
UPLOADS_DIR.mkdir(exist_ok=True)

# Present only in the Docker image (see Dockerfile) — absent in local dev,
# where Vite serves the frontend on its own port instead.
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    app.state.vault_client = VaultClient()
    app.state.calendar_cache = None

    # Restore the configured vault-folder scope (Settings page) — kept in
    # sync at runtime by the settings PATCH endpoint. See VaultClient's
    # root_path docstring.
    async with AsyncSession(engine) as _session:
        _settings_row = (await _session.exec(select(SettingsRow))).first()
        if _settings_row:
            app.state.vault_client.root_path = _settings_row.vault_folder_path or ""

    # Plain async functions, not lambdas — APScheduler's asyncio executor
    # only awaits jobs it recognizes as coroutine functions; a lambda that
    # merely returns a coroutine isn't one, and its coroutine would never
    # actually get awaited.
    async def _refresh_calendar_job() -> None:
        await refresh_calendar_cache(app)

    async def _nudge_check_job() -> None:
        await check_nudges(app.state.vault_client)

    scheduler.add_job(_refresh_calendar_job, "interval", minutes=5, next_run_time=datetime.now())
    scheduler.add_job(_nudge_check_job, "interval", minutes=15)
    scheduler.start()

    yield

    scheduler.shutdown()
    await app.state.vault_client.aclose()


app = FastAPI(title="Basecamp API", lifespan=lifespan)

# Dev-only: Vite serves the frontend on a different port than uvicorn.
# In production the same FastAPI app serves the built static files, so no
# cross-origin request is ever made (see CLAUDE.md Phase 10).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(vault.router)
app.include_router(dashboard.router)
app.include_router(settings.router)
app.include_router(matrix.router)
app.include_router(habits.router)
app.include_router(dump.router)
app.include_router(quiz.router)
app.include_router(calendar.router)
app.include_router(notifications.router)
app.include_router(subjects.router)
app.include_router(canvas.router)

app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")


@app.get("/api/health")
async def health():
    return {"status": "ok"}


if STATIC_DIR.exists():
    app.mount("/assets", StaticFiles(directory=STATIC_DIR / "assets"), name="assets")

    # Registered last, after every /api/* router above, so it only ever
    # catches requests those didn't match. Serves a real built file
    # (favicon.svg, sw.js, ...) when one exists at that path, and falls
    # back to index.html otherwise — the standard SPA history-mode pattern,
    # since vue-router routes like /explorer have no matching file on disk.
    @app.get("/{full_path:path}")
    async def spa_fallback(full_path: str):
        candidate = STATIC_DIR / full_path
        if candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(STATIC_DIR / "index.html")
