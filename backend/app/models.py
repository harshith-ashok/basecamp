from datetime import datetime, date

from sqlmodel import Field, SQLModel


def _now() -> datetime:
    return datetime.utcnow()


class DashboardLayout(SQLModel, table=True):
    """Card order/visibility on the dashboard shell (Phase 2). Local-only."""

    id: int | None = Field(default=None, primary_key=True)
    card_id: str = Field(index=True, unique=True)
    position: int = 0
    visible: bool = True


class MatrixOverride(SQLModel, table=True):
    """Manual quadrant placement for a vault task, so re-sync from the vault
    doesn't fight the user's drag (Phase 4). Outbox pattern: `synced=False`
    until a background job writes the override back into the vault note."""

    id: int | None = Field(default=None, primary_key=True)
    task_ref: str = Field(index=True)  # vault note path (+ optional block id)
    quadrant: str  # "urgent_important" | "urgent_not_important" | ...
    position: int = 0
    synced: bool = False
    updated_at: datetime = Field(default_factory=_now)


class Habit(SQLModel, table=True):
    """A habit definition (Phase 5). Local-only, not synced to the vault."""

    id: int | None = Field(default=None, primary_key=True)
    name: str
    kind: str  # "time" | "goal"
    color: str = "#2A5DB0"
    schedule: str | None = None  # kind="time": a single daily "HH:MM" (24h) slot
    weekly_target: int | None = None  # kind="goal": target count per week
    created_at: datetime = Field(default_factory=_now)


class HabitLog(SQLModel, table=True):
    """A single completion/count entry for a habit on a given day (Phase 5)."""

    id: int | None = Field(default=None, primary_key=True)
    habit_id: int = Field(foreign_key="habit.id", index=True)
    log_date: date
    count: int = 1
    created_at: datetime = Field(default_factory=_now)


class DumpQueueItem(SQLModel, table=True):
    """A pasted/dropped item awaiting AI categorization + user confirmation
    (Phase 6). Outbox pattern: written to the vault once confirmed."""

    id: int | None = Field(default=None, primary_key=True)
    content_type: str  # "text" | "image" | "pdf"
    content: str  # raw text, or a path/reference for binary uploads
    status: str = "pending"  # "pending" | "confirmed" | "rejected"
    suggested_subject: str | None = None
    confirmed_subject: str | None = None
    vault_path: str | None = None  # set once written into the vault on confirm
    synced: bool = False
    created_at: datetime = Field(default_factory=_now)


class Quiz(SQLModel, table=True):
    """A generated quiz's metadata (Phase 7). Outbox pattern: the note is
    written to the vault once generated; `synced` tracks that write."""

    id: int | None = Field(default=None, primary_key=True)
    name: str
    subject: str
    vault_path: str | None = None
    synced: bool = False
    created_at: datetime = Field(default_factory=_now)


class QuizQuestion(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    quiz_id: int = Field(foreign_key="quiz.id", index=True)
    question: str
    answer: str
    explanation: str | None = None
    position: int = 0


class Settings(SQLModel, table=True):
    """Singleton row of user-configurable app settings (Phase 9)."""

    id: int | None = Field(default=None, primary_key=True)
    vault_folder_path: str = ""  # "" = vault root
    master_note_path: str | None = None
    semester: str | None = None
    year: int | None = None
    quiet_hours_start: str | None = None  # "HH:MM"
    quiet_hours_end: str | None = None
    ollama_model: str | None = None
    vision_model: str | None = None  # Dump-space image OCR (Phase 6 addendum)
    nudges_enabled: bool = True
    timetable_image_path: str | None = None  # served from /uploads
    updated_at: datetime = Field(default_factory=_now)


class NotificationLog(SQLModel, table=True):
    """A generated nudge. One row feeds both delivery channels (Phase 8):
    the scheduler attempts Web Push immediately, and the macOS helper polls
    `GET /api/notifications/pending` (delivered=False rows) and acks them."""

    id: int | None = Field(default=None, primary_key=True)
    kind: str  # "task_due" | "habit_reminder" | "test"
    title: str = "Basecamp"
    message: str
    dedupe_key: str | None = Field(default=None, index=True, unique=True)  # e.g. "task_due:{path}:{date}"
    sent_at: datetime = Field(default_factory=_now)
    delivered: bool = False


class PushSubscription(SQLModel, table=True):
    """A browser's Web Push subscription (Phase 8)."""

    id: int | None = Field(default=None, primary_key=True)
    endpoint: str = Field(unique=True)
    p256dh: str
    auth: str
    created_at: datetime = Field(default_factory=_now)


class Subject(SQLModel, table=True):
    """A user-assigned color for a subject tag (Phase 9). Referenced
    everywhere a subject shows up — Explorer tag chips, Eisenhower task
    accents, the dashboard subjects card, Dump space groups — via the
    shared `useSubjectsStore` on the frontend rather than re-fetched
    per-component, so a color change here propagates immediately."""

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(unique=True)
    color: str = "#6F6C60"
    created_at: datetime = Field(default_factory=_now)
