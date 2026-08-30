from datetime import datetime

from fastapi import APIRouter, Request, Response

from app.calendar_feed import build_calendar

router = APIRouter(prefix="/api", tags=["calendar"])


@router.get("/calendar/status")
async def calendar_status(request: Request):
    cache = getattr(request.app.state, "calendar_cache", None)
    if cache is None:
        return {"generated_at": None, "event_count": 0}
    return {"generated_at": cache["generated_at"].isoformat(), "event_count": cache["event_count"]}


@router.get("/calendar.ics")
async def calendar_ics(request: Request):
    cache = request.app.state.calendar_cache
    if cache is None:
        ics_bytes, count = await build_calendar(request.app.state.vault_client)
        cache = {"ics": ics_bytes, "event_count": count, "generated_at": datetime.now()}
        request.app.state.calendar_cache = cache
    return Response(content=cache["ics"], media_type="text/calendar")
