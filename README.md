# Basecamp

A self-hosted study dashboard built around an Obsidian vault. One screen, one tab, everything a semester needs: what's urgent, what's due, what to review, and a live window into the notes themselves.

Basecamp doesn't duplicate your vault — it reads and writes it directly (through Obsidian's Local REST API), so your notes stay the single source of truth. The dashboard is just a faster way to look at them, act on them, and get nudged about them.

## Features

- **Eisenhower Matrix** — tasks pulled automatically from tagged vault notes (due date + weight), auto-sorted into urgent/important quadrants, with manual drag-to-override that survives the next sync.
- **Habit Tracker** — schedule-based habits (today's time blocks, marked live against server time) and goal-based habits (weekly targets with a heatmap), streaks with a one-day grace period.
- **Quiz AI** — paste a block of Q&A text (a Google Form export, a study sheet) and get back a structured, auto-tagged quiz note saved straight into the matching subject folder.
- **Dump Space** — a fast inbox for anything you don't have time to file properly yet (text, images, PDFs); an AI agent proposes a subject tag — for images, a vision model reads the picture first — you confirm, it lands in the vault.
- **Calendar Feed** — a subscribable `.ics` feed generated from vault due-dates, kept in sync in the background, so deadlines show up in Google Calendar without manual re-entry.
- **Vault Explorer** — a live tree view of the vault itself: markdown renders with frontmatter tags as chips, images preview inline, PDFs get a viewer, Excalidraw sketches get a thumbnail.
- **Canvas** — a quick hand-drawing tool (pen, shapes, color, weight) for sketching something new without leaving the dashboard, saved straight into the vault.
- **Notifications** — quiet-hours-aware nudges for upcoming tasks and habits, delivered via Web Push in the browser and native macOS notifications on the host.
- **Settings** — vault path, semester/year, subject colors, quiet hours, and model picker, all changeable without a restart; AI can also draft a Map-of-Content master note for a folder on request.

## Why it works offline-first

Every write that conceptually belongs in the vault (quiz results, dump categorization, matrix overrides) is saved to a local database immediately and flushed to the vault in the background. If Obsidian or its plugin is briefly unreachable, the dashboard keeps working — nothing is ever lost waiting on a round trip.

## Stack

- **Frontend:** Vue 3, Vite, Tailwind, Pinia, GSAP
- **Backend:** FastAPI, SQLite (via SQLModel), APScheduler for background jobs
- **AI:** LangGraph agent loop calling Ollama for local inference, using the vault's existing MCP server as its toolset
- **Vault access:** entirely through the Obsidian Local REST API plugin — no direct filesystem access
- **Packaging:** one Docker image (backend serves the built frontend); a small non-dockerized helper script handles native macOS notifications

## Status

All 11 build phases are complete — every feature above is real and verified against a live vault, not a mockup. See [CLAUDE.md](./CLAUDE.md) for the full build plan, plus what was verified and how at each phase.

- [x] Phase 0 — Environment confirmed (vault API, Ollama, build, Excalidraw format)
- [x] Phase 1 — Backend skeleton + vault connection layer
- [x] Phase 2 — Dashboard shell
- [x] Phase 3 — Vault Explorer
- [x] Phase 4 — Eisenhower Matrix
- [x] Phase 5 — Habits
- [x] Phase 6 — Dump space + AI categorization
- [x] Phase 7 — Quiz AI
- [x] Phase 8 — Calendar + notifications
- [x] Phase 9 — Settings
- [x] Phase 10 — Package and ship
- [x] Phase 11 — Canvas (hand-drawn sketches)

## Setup

Copy `.env.example` to `.env` and fill in your vault API key (find it in Obsidian → Settings → Local REST API) and Ollama config.

### Docker (recommended)

```bash
docker compose up
```

Open `http://localhost:8000`. One image serves both the API and the built frontend; the vault and Ollama stay on your host and are reached via `host.docker.internal`. Data (the SQLite file and uploaded images) persists in named volumes across restarts.

### Running from source

**Frontend:**

```bash
npm install
npm run dev
```

**Backend:**

```bash
cd backend
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt
./.venv/bin/uvicorn app.main:app --reload --port 8000
```

**macOS notifications (optional):** native Notification Center delivery runs as a separate script, not inside the backend — see [macos-helper/README.md](./macos-helper/README.md).
