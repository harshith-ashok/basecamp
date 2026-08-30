from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.config import settings
from app.db import get_session
from app.models import NotificationLog, PushSubscription
from app.webpush_client import send_push

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("/vapid-public-key")
async def vapid_public_key():
    return {"key": settings.vapid_public_key}


@router.post("/subscribe")
async def subscribe(body: dict, session: AsyncSession = Depends(get_session)):
    endpoint = body.get("endpoint")
    keys = body.get("keys") or {}
    if not endpoint or not keys.get("p256dh") or not keys.get("auth"):
        raise HTTPException(status_code=400, detail="endpoint and keys.p256dh/auth are required")

    existing = (await session.exec(select(PushSubscription).where(PushSubscription.endpoint == endpoint))).first()
    if existing:
        return existing

    row = PushSubscription(endpoint=endpoint, p256dh=keys["p256dh"], auth=keys["auth"])
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row


@router.post("/unsubscribe")
async def unsubscribe(body: dict, session: AsyncSession = Depends(get_session)):
    endpoint = body.get("endpoint")
    row = (await session.exec(select(PushSubscription).where(PushSubscription.endpoint == endpoint))).first()
    if row:
        await session.delete(row)
        await session.commit()
    return {"status": "ok"}


@router.get("/pending")
async def pending(session: AsyncSession = Depends(get_session)):
    result = await session.exec(
        select(NotificationLog).where(NotificationLog.delivered == False).order_by(NotificationLog.sent_at)  # noqa: E712
    )
    return result.all()


@router.post("/{notification_id}/ack")
async def ack(notification_id: int, session: AsyncSession = Depends(get_session)):
    row = await session.get(NotificationLog, notification_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Not found")
    row.delivered = True
    session.add(row)
    await session.commit()
    return {"status": "ok"}


@router.post("/test")
async def send_test(session: AsyncSession = Depends(get_session)):
    row = NotificationLog(kind="test", title="Basecamp test", message="This is a test nudge.")
    session.add(row)
    await session.commit()
    await session.refresh(row)

    subs = (await session.exec(select(PushSubscription))).all()
    pushed = 0
    for sub in subs:
        ok = await send_push(
            {"endpoint": sub.endpoint, "keys": {"p256dh": sub.p256dh, "auth": sub.auth}},
            row.title,
            row.message,
        )
        pushed += 1 if ok else 0

    return {"notification": row, "pushed_to_browsers": pushed, "browser_subscriptions": len(subs)}
