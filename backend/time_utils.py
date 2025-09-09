from datetime import datetime, date, time as dtime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def _tz(tzname: str) -> ZoneInfo:
    """
    Возвращает объект таймзоны. Если tzname неверная/недоступна,
    бросает ValueError с понятным сообщением (а не 500).
    На Windows требуется пакет 'tzdata'.
    """
    try:
        return ZoneInfo(tzname)
    except ZoneInfoNotFoundError:
        raise ValueError(
            f"Unknown timezone: {tzname}. On Windows install 'tzdata' and use a valid IANA name (e.g. Europe/Warsaw)."
        )


def to_utc(dt: datetime, tzname: str) -> datetime:
    """
    Если dt naive (без tzinfo) — считаем, что это локальное время в tzname.
    Если dt aware — просто приводим к UTC.
    """
    if dt.tzinfo is None:
        local = dt.replace(tzinfo=_tz(tzname))
    else:
        local = dt
    return local.astimezone(timezone.utc)


def day_bounds_utc(local_day: date, tzname: str):
    """
    Возвращает (start_utc, end_utc) для локального дня [00:00:00, 23:59:59.999999] в заданной TZ.
    """
    tz = _tz(tzname)
    start_local = datetime.combine(local_day, dtime(0, 0)).replace(tzinfo=tz)
    end_local = datetime.combine(local_day, dtime(23, 59, 59, 999999)).replace(tzinfo=tz)
    return start_local.astimezone(timezone.utc), end_local.astimezone(timezone.utc)