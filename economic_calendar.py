"""Official economic release calendar adapters for MAHLIKA."""
import urllib.request
import urllib.parse
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

BLS_ICS_URL = "https://www.bls.gov/schedule/news_release/bls.ics"
BLS_SCHEDULE_URL = "https://www.bls.gov/schedule/"
DEFAULT_BLS_TZ = "America/New_York"
PFEI_TERMS = (
    "employment situation", "consumer price index", "producer price index",
    "import and export price indexes", "real earnings", "employment cost index",
    "productivity and costs",
)


def _unfold(text):
    lines = []
    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if line.startswith((" ", "\t")) and lines:
            lines[-1] += line[1:]
        elif line:
            lines.append(line)
    return lines


def _unescape(value):
    return (value.replace("\\n", "\n").replace("\\N", "\n")
            .replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\"))


def _parse_property(line):
    left, sep, value = line.partition(":")
    if not sep:
        return "", {}, ""
    parts = left.split(";")
    key = parts[0].upper()
    params = {}
    for part in parts[1:]:
        name, eq, val = part.partition("=")
        if eq:
            params[name.upper()] = val.strip('"')
    return key, params, _unescape(value)


def _nth_sunday(year, month, occurrence):
    first = date(year, month, 1)
    first_sunday = 1 + ((6 - first.weekday()) % 7)
    return first_sunday + 7 * (occurrence - 1)


def _eastern_timezone(local_dt):
    """Modern US Eastern DST rules; avoids a Windows tzdata dependency."""
    start = datetime(local_dt.year, 3, _nth_sunday(local_dt.year, 3, 2), 2, 0)
    end = datetime(local_dt.year, 11, _nth_sunday(local_dt.year, 11, 1), 2, 0)
    offset = -4 if start <= local_dt < end else -5
    return timezone(timedelta(hours=offset))


def _parse_start(value, params, default_tz=DEFAULT_BLS_TZ):
    if params.get("VALUE", "").upper() == "DATE" or (len(value) == 8 and "T" not in value):
        parsed = datetime.combine(date(int(value[:4]), int(value[4:6]), int(value[6:8])), time.min)
        tz_name = params.get("TZID", default_tz)
    elif value.endswith("Z"):
        parsed = datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        tz_name = "UTC"
        return parsed, tz_name
    else:
        parsed = datetime.strptime(value, "%Y%m%dT%H%M%S")
        tz_name = params.get("TZID", default_tz)
    if tz_name in ("UTC", "Etc/UTC", "GMT"):
        return parsed.replace(tzinfo=timezone.utc), "UTC"
    if tz_name in ("America/New_York", "US/Eastern"):
        return parsed.replace(tzinfo=_eastern_timezone(parsed)), "America/New_York"
    try:
        zone = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError as exc:
        raise ValueError("Unknown calendar timezone: " + tz_name) from exc
    return parsed.replace(tzinfo=zone), tz_name


def parse_ics(text, default_tz=DEFAULT_BLS_TZ):
    """Parse explicit VEVENT entries. RRULE expansion is intentionally not guessed."""
    events = []
    current = None
    for line in _unfold(text):
        upper = line.upper()
        if upper == "BEGIN:VEVENT":
            current = {}
            continue
        if upper == "END:VEVENT":
            if current:
                summary = current.get("SUMMARY", "").strip()
                raw_start = current.get("DTSTART", ("", {}))
                raw_uid = current.get("UID", "")
                if summary and raw_start[0]:
                    try:
                        start, tz_name = _parse_start(raw_start[0], raw_start[1], default_tz)
                    except (TypeError, ValueError):
                        current = None
                        continue
                    lower_summary = summary.casefold()
                    if "holiday" in lower_summary:
                        classification = "Holiday"
                    elif any(term in lower_summary for term in PFEI_TERMS):
                        classification = "PFEI"
                    else:
                        classification = "Other BLS release"
                    events.append({
                        "uid": raw_uid or (summary + "|" + start.isoformat()),
                        "summary": summary[:300],
                        "start_utc": start.astimezone(timezone.utc).isoformat(),
                        "start_local": start.isoformat(),
                        "timezone": tz_name,
                        "country": "United States",
                        "classification": classification,
                        "status": current.get("STATUS", "CONFIRMED").upper(),
                        "description": current.get("DESCRIPTION", "")[:2000],
                        "event_url": current.get("URL", "") if current.get("URL", "").startswith(("https://", "http://")) else BLS_SCHEDULE_URL,
                        "source": "US Bureau of Labor Statistics",
                        "source_url": BLS_SCHEDULE_URL,
                    })
            current = None
            continue
        if current is None:
            continue
        key, params, value = _parse_property(line)
        if key == "DTSTART":
            current[key] = (value, params)
        elif key in ("SUMMARY", "DESCRIPTION", "UID", "STATUS", "URL"):
            current[key] = value
    return events


def fetch_bls_calendar(timeout=20):
    request = urllib.request.Request(
        BLS_ICS_URL,
        headers={"User-Agent": "MAHLIKA-Educational-Media/1.0", "Accept": "text/calendar"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read(2_000_000)
    text = raw.decode("utf-8-sig", "replace")
    if "BEGIN:VCALENDAR" not in text or "BEGIN:VEVENT" not in text:
        raise ValueError("BLS calendar response was not a valid iCalendar feed.")
    events = parse_ics(text)
    if not events:
        raise ValueError("BLS calendar contained no parseable scheduled events.")
    return events
