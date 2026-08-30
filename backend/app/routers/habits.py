from collections import defaultdict
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.db import get_session
from app.models import Habit, HabitLog

router = APIRouter(prefix="/api/habits", tags=["habits"])

HEATMAP_DAYS = 182  # 26 weeks, matches mockups/habits.html


def calc_streak(done_dates: set[date], today: date) -> int:
    """Consecutive days done, walking back from today, with a one-day grace
    period: exactly one missed day anywhere in the chain is forgiven before
    the streak is considered broken. Today not being done yet never counts
    as a miss (the day isn't over) and never consumes the grace."""
    streak = 1 if today in done_dates else 0
    grace_used = False
    cursor = today - timedelta(days=1)
    oldest_allowed = today - timedelta(days=730)  # safety cap
    while cursor >= oldest_allowed:
        if cursor in done_dates:
            streak += 1
        elif not grace_used:
            grace_used = True
        else:
            break
        cursor -= timedelta(days=1)
    return streak


@router.get("")
async def list_habits(session: AsyncSession = Depends(get_session)):
    habits = (await session.exec(select(Habit))).all()
    if not habits:
        return []

    window_start = date.today() - timedelta(days=HEATMAP_DAYS - 1)
    logs = (await session.exec(select(HabitLog).where(HabitLog.log_date >= window_start))).all()

    logs_by_habit: dict[int, dict[date, int]] = defaultdict(dict)
    for log in logs:
        logs_by_habit[log.habit_id][log.log_date] = logs_by_habit[log.habit_id].get(log.log_date, 0) + log.count

    today = date.today()
    result = []
    for habit in habits:
        by_date = logs_by_habit.get(habit.id, {})
        entry = {
            "id": habit.id,
            "name": habit.name,
            "kind": habit.kind,
            "color": habit.color,
            "schedule": habit.schedule,
            "weekly_target": habit.weekly_target,
        }
        if habit.kind == "time":
            done_dates = {d for d, c in by_date.items() if c > 0}
            entry["done_today"] = today in done_dates
            entry["streak"] = calc_streak(done_dates, today)
        else:
            entry["heatmap"] = [
                {"date": (window_start + timedelta(days=i)).isoformat(), "count": by_date.get(window_start + timedelta(days=i), 0)}
                for i in range(HEATMAP_DAYS)
            ]
            week_start = today - timedelta(days=today.weekday())
            entry["this_week_count"] = sum(c for d, c in by_date.items() if d >= week_start)
        result.append(entry)

    return result


@router.post("")
async def create_habit(habit: dict, session: AsyncSession = Depends(get_session)):
    kind = habit.get("kind")
    if kind not in ("time", "goal"):
        raise HTTPException(status_code=400, detail="kind must be 'time' or 'goal'")
    row = Habit(
        name=habit["name"],
        kind=kind,
        color=habit.get("color", "#2A5DB0"),
        schedule=habit.get("schedule") if kind == "time" else None,
        weekly_target=habit.get("weekly_target") if kind == "goal" else None,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row


@router.patch("/{habit_id}")
async def update_habit(habit_id: int, patch: dict, session: AsyncSession = Depends(get_session)):
    row = await session.get(Habit, habit_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Habit not found")
    for field in ("name", "color", "schedule", "weekly_target"):
        if field in patch:
            setattr(row, field, patch[field])
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row


@router.delete("/{habit_id}")
async def delete_habit(habit_id: int, session: AsyncSession = Depends(get_session)):
    row = await session.get(Habit, habit_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Habit not found")
    await session.delete(row)
    for log in (await session.exec(select(HabitLog).where(HabitLog.habit_id == habit_id))).all():
        await session.delete(log)
    await session.commit()
    return {"status": "ok"}


@router.post("/{habit_id}/toggle")
async def toggle_today(habit_id: int, session: AsyncSession = Depends(get_session)):
    """Time-kind habits only: flips whether today is logged done."""
    habit = await session.get(Habit, habit_id)
    if habit is None:
        raise HTTPException(status_code=404, detail="Habit not found")

    today = date.today()
    existing = (
        await session.exec(select(HabitLog).where(HabitLog.habit_id == habit_id, HabitLog.log_date == today))
    ).first()
    if existing:
        await session.delete(existing)
        done_today = False
    else:
        session.add(HabitLog(habit_id=habit_id, log_date=today, count=1))
        done_today = True
    await session.commit()
    return {"done_today": done_today}


@router.post("/{habit_id}/increment")
async def increment_today(habit_id: int, session: AsyncSession = Depends(get_session)):
    """Goal-kind habits only: adds 1 to today's logged count."""
    habit = await session.get(Habit, habit_id)
    if habit is None:
        raise HTTPException(status_code=404, detail="Habit not found")

    today = date.today()
    existing = (
        await session.exec(select(HabitLog).where(HabitLog.habit_id == habit_id, HabitLog.log_date == today))
    ).first()
    if existing:
        existing.count += 1
        session.add(existing)
    else:
        existing = HabitLog(habit_id=habit_id, log_date=today, count=1)
        session.add(existing)
    await session.commit()
    await session.refresh(existing)
    return {"count": existing.count}
