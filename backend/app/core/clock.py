"""Calendar days in the user's own time zone. Timestamps are stored in UTC without a zone."""
from contextvars import ContextVar
from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo

_zone: ContextVar = ContextVar("time_zone", default=timezone.utc)


def use_zone(name: str | None) -> None:
    """Called once per request with the browser's IANA zone name."""
    try:
        _zone.set(ZoneInfo(name) if name and len(name) < 64 else timezone.utc)
    except Exception:  # noqa: BLE001  unknown or malformed name
        _zone.set(timezone.utc)


def zone_name() -> str:
    return str(_zone.get())


def local(d: datetime) -> datetime:
    """Stored UTC timestamp -> the user's wall clock."""
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).astimezone(_zone.get())


def today() -> date:
    return datetime.now(_zone.get()).date()


def day_start(d: date) -> datetime:
    """Midnight of a day in the user's zone, as stored UTC."""
    return to_utc(datetime.combine(d, time.min, tzinfo=_zone.get()))


def to_utc(d: datetime) -> datetime:
    """Any incoming timestamp -> naive UTC. Values without a zone are taken as UTC."""
    return d.astimezone(timezone.utc).replace(tzinfo=None) if d.tzinfo else d
