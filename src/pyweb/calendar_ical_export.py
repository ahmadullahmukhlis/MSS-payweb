"""Bounded iCalendar export for application and scheduling events."""
from dataclasses import dataclass
from datetime import date, datetime, timezone
from urllib.parse import urlsplit


def escape_text(value: str) -> str:
    if not isinstance(value, str) or len(value) > 8192 or any(ord(c) < 32 and c not in "\r\n\t" or ord(c) == 127 for c in value):
        raise ValueError("Invalid calendar text")
    return value.replace("\r\n", "\n").replace("\r", "\n").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n").replace("\t", " ")


def fold_line(line: str) -> str:
    if "\r" in line or "\n" in line:
        raise ValueError("Invalid content line")
    rows, chunk, size = [], "", 0
    for char in line:
        width = len(char.encode("utf-8"))
        if size + width > 75:
            rows.append(chunk)
            chunk, size = " ", 1
        chunk += char
        size += width
    return "\r\n".join([*rows, chunk])


def _utc(value: datetime) -> str:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("Timezone-aware datetime required")
    v = value.astimezone(timezone.utc)
    return f"{v.year:04d}{v.month:02d}{v.day:02d}T{v.hour:02d}{v.minute:02d}{v.second:02d}Z"


def _day(value: date) -> str:
    return f"{value.year:04d}{value.month:02d}{value.day:02d}"


@dataclass(frozen=True)
class CalendarEvent:
    uid: str
    summary: str
    start: date | datetime
    end: date | datetime
    stamp: datetime
    description: str = ""
    location: str = ""
    url: str | None = None
    sequence: int = 0
    status: str = "CONFIRMED"
    transparent: bool = False

    def lines(self) -> list[str]:
        if not self.uid or not self.summary:
            raise ValueError("UID and summary required")
        if type(self.sequence) is not int or not 0 <= self.sequence <= 2147483647:
            raise ValueError("Invalid sequence")
        if self.status not in ("CONFIRMED", "TENTATIVE", "CANCELLED") or type(self.transparent) is not bool:
            raise ValueError("Invalid event status")
        if type(self.start) is date and type(self.end) is date:
            if self.end <= self.start:
                raise ValueError("Exclusive end must follow start")
            bounds = ["DTSTART;VALUE=DATE:" + _day(self.start), "DTEND;VALUE=DATE:" + _day(self.end)]
        elif isinstance(self.start, datetime) and isinstance(self.end, datetime):
            start, end = _utc(self.start), _utc(self.end)
            if end <= start:
                raise ValueError("End must follow start at second precision")
            bounds = ["DTSTART:" + start, "DTEND:" + end]
        else:
            raise ValueError("Matching event date types required")
        rows = ["BEGIN:VEVENT", "UID:" + escape_text(self.uid), "DTSTAMP:" + _utc(self.stamp), *bounds,
                "SUMMARY:" + escape_text(self.summary), f"SEQUENCE:{self.sequence}", "STATUS:" + self.status,
                "TRANSP:" + ("TRANSPARENT" if self.transparent else "OPAQUE")]
        for key, value in (("DESCRIPTION", self.description), ("LOCATION", self.location)):
            if value:
                rows.append(key + ":" + escape_text(value))
        if self.url is not None:
            if not isinstance(self.url, str) or len(self.url) > 2048 or any(ord(c) <= 32 or ord(c) >= 127 for c in self.url):
                raise ValueError("Invalid event URL")
            parsed = urlsplit(self.url)
            if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username is not None:
                raise ValueError("Invalid event URL")
            rows.append("URL:" + self.url)
        return [*rows, "END:VEVENT"]


def export_calendar(events, *, max_events=1000, max_bytes=2_000_000) -> bytes:
    if type(max_events) is not int or type(max_bytes) is not int or max_events < 0 or max_bytes <= 0:
        raise ValueError("Invalid calendar budget")
    output = bytearray()
    def append(lines):
        for line in lines:
            data = (fold_line(line) + "\r\n").encode("utf-8")
            if len(output) + len(data) > max_bytes:
                raise ValueError("Calendar byte budget exceeded")
            output.extend(data)
    append(["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//MSS-PayWeb//Calendar//EN", "CALSCALE:GREGORIAN"])
    seen = set()
    for index, event in enumerate(events):
        if index >= max_events:
            raise ValueError("Calendar event budget exceeded")
        if not isinstance(event, CalendarEvent):
            raise TypeError("Expected CalendarEvent")
        lines = event.lines()
        if event.uid in seen:
            raise ValueError("Duplicate event UID")
        seen.add(event.uid)
        append(lines)
    append(["END:VCALENDAR"])
    return bytes(output)


def calendar_response(events, **limits):
    """Return a downloadable, private calendar response for authorized events."""
    from starlette.responses import Response
    return Response(export_calendar(events, **limits), media_type="text/calendar",
                    headers={"Content-Disposition": 'attachment; filename="calendar.ics"', "Cache-Control": "private, no-store"})
