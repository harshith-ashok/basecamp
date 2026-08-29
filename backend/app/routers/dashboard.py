from fastapi import APIRouter, Depends
from sqlmodel import delete, select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.db import get_session
from app.models import DashboardLayout

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

# Card ids known to the dashboard shell. Titles/bodies are frontend concerns;
# the backend only persists order + visibility per card id.
DEFAULT_CARD_IDS = [
    "timetable",
    "ai_suggestion",
    "eisenhower",
    "dump",
    "habits",
    "subjects",
]


@router.get("/layout")
async def get_layout(session: AsyncSession = Depends(get_session)):
    result = await session.exec(select(DashboardLayout).order_by(DashboardLayout.position))
    rows = result.all()
    if rows:
        return rows

    rows = [
        DashboardLayout(card_id=card_id, position=i, visible=True)
        for i, card_id in enumerate(DEFAULT_CARD_IDS)
    ]
    session.add_all(rows)
    await session.commit()
    for row in rows:
        await session.refresh(row)
    return rows


@router.put("/layout")
async def save_layout(layout: list[dict], session: AsyncSession = Depends(get_session)):
    await session.exec(delete(DashboardLayout))
    rows = [
        DashboardLayout(
            card_id=item["card_id"],
            position=item["position"],
            visible=item.get("visible", True),
        )
        for item in layout
    ]
    session.add_all(rows)
    await session.commit()
    for row in rows:
        await session.refresh(row)
    return sorted(rows, key=lambda r: r.position)
