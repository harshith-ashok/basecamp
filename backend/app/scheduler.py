"""APScheduler jobs (Phase 8): periodic calendar-feed refresh, and the
task/habit nudge check that feeds NotificationLog (see its docstring for
how one row serves both delivery channels)."""

from __future__ import annotations

from datetime import date, datetime, time as dtime

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.calendar_feed import build_calendar
from app.db import engine
from app.models import Habit, HabitLog, NotificationLog, PushSubscription
from app.models import Settings as SettingsRow
from app.routers.matrix import URGENT_WITHIN_DAYS, parse_due
from app.vault_client import VaultClient, VaultUnreachableError
from app.webpush_client import send_push

HABIT_REMINDER_HOUR = 20  # don't nag about undone time-based habits before 8pm


def _in_quiet_hours(start: str | None, end: str | None, now: dtime) -> bool:
    if not start or not end:
        return False
    try:
        s = dtime.fromisoformat(start)
        e = dtime.fromisoformat(end)
    except ValueError:
        return False
    if s <= e:
        return s <= now < e
    return now >= s or now < e  # window wraps past midnight


async def _deliver(session: AsyncSession, row: NotificationLog) -> None:
    subs = (await session.exec(select(PushSubscription))).all()
    for sub in subs:
        await send_push({"endpoint": sub.endpoint, "keys": {"p256dh": sub.p256dh, "auth": sub.auth}}, row.title, row.message)


async def _create_and_deliver(session: AsyncSession, dedupe_key: str, kind: str, title: str, message: str) -> None:
    exists = (await session.exec(select(NotificationLog).where(NotificationLog.dedupe_key == dedupe_key))).first()
    if exists:
        return
    row = NotificationLog(kind=kind, title=title, message=message, dedupe_key=dedupe_key)
    session.add(row)
    await session.commit()
    await session.refresh(row)
    await _deliver(session, row)


async def check_nudges(vault_client: VaultClient) -> None:
    async with AsyncSession(engine) as session:
        settings_row = (await session.exec(select(SettingsRow))).first()
        if settings_row and not settings_row.nudges_enabled:
            return
        now = datetime.now()
        if settings_row and _in_quiet_hours(settings_row.quiet_hours_start, settings_row.quiet_hours_end, now.time()):
            return

        today = date.today()

        try:
            paths = await vault_client.find_notes_with_frontmatter_field("due")
        except VaultUnreachableError:
            paths = []

        for path in paths:
            try:
                note = await vault_client.get_note(path)
            except VaultUnreachableError:
                continue
            due = parse_due(note.get("frontmatter", {}).get("due"))
            if due is None or due < today or (due - today).days > URGENT_WITHIN_DAYS:
                continue
            title = path.rsplit("/", 1)[-1].removesuffix(".md")
            await _create_and_deliver(
                session,
                dedupe_key=f"task_due:{path}:{today.isoformat()}",
                kind="task_due",
                title="Due soon",
                message=f'"{title}" is due {due.isoformat()}.',
            )

        if now.hour >= HABIT_REMINDER_HOUR:
            habits = (await session.exec(select(Habit).where(Habit.kind == "time"))).all()
            for habit in habits:
                logged = (
                    await session.exec(
                        select(HabitLog).where(HabitLog.habit_id == habit.id, HabitLog.log_date == today)
                    )
                ).first()
                if logged:
                    continue
                await _create_and_deliver(
                    session,
                    dedupe_key=f"habit_reminder:{habit.id}:{today.isoformat()}",
                    kind="habit_reminder",
                    title="Habit reminder",
                    message=f"You haven't logged \"{habit.name}\" today.",
                )


async def refresh_calendar_cache(app) -> None:
    try:
        ics_bytes, count = await build_calendar(app.state.vault_client)
    except VaultUnreachableError:
        return
    app.state.calendar_cache = {"ics": ics_bytes, "generated_at": datetime.now(), "event_count": count}
