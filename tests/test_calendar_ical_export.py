from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
import pytest
from pyweb.calendar_ical_export import CalendarEvent, export_calendar, fold_line, calendar_response

STAMP = datetime(2026, 1, 1, tzinfo=timezone.utc)
EVENT = CalendarEvent("one@example.org", "A meeting", date(2026, 1, 2), date(2026, 1, 3), STAMP)

def test_all_day():
    assert b"DTSTART;VALUE=DATE:20260102\r\nDTEND;VALUE=DATE:20260103" in export_calendar([EVENT])

def test_utc():
    local = STAMP.astimezone(timezone(timedelta(hours=5)))
    assert b"DTSTART:20260101T000000Z" in export_calendar([replace(EVENT, start=local, end=local+timedelta(hours=1))])

def test_escape():
    assert b"SUMMARY:a\\,b\\;c\\nEND:VEVENT" in export_calendar([replace(EVENT, summary="a,b;c\nEND:VEVENT")])

def test_fold():
    source = "SUMMARY:" + "é" * 100
    folded = fold_line(source)
    assert all(len(row.encode()) <= 75 for row in folded.split("\r\n"))
    assert folded.replace("\r\n ", "") == source

def test_metadata():
    data = export_calendar([replace(EVENT, location="Office", description="Agenda", sequence=2, status="TENTATIVE", transparent=True, url="https://example.org")])
    for line in (b"LOCATION:Office", b"DESCRIPTION:Agenda", b"SEQUENCE:2", b"STATUS:TENTATIVE", b"TRANSP:TRANSPARENT", b"URL:https://example.org"):
        assert line in data

@pytest.mark.parametrize("event", [replace(EVENT, end=EVENT.start), replace(EVENT, stamp=STAMP.replace(tzinfo=None)), replace(EVENT, url="https://example.org\nX:evil"), replace(EVENT, sequence=-1), replace(EVENT, status="UNKNOWN")])
def test_invalid(event):
    with pytest.raises(ValueError):
        export_calendar([event])

def test_duplicate():
    with pytest.raises(ValueError):
        export_calendar([EVENT, EVENT])

def test_count():
    with pytest.raises(ValueError):
        export_calendar([EVENT], max_events=0)

def test_bytes():
    with pytest.raises(ValueError):
        export_calendar([EVENT], max_bytes=20)

def test_response():
    response = calendar_response([EVENT])
    assert response.headers["cache-control"] == "private, no-store"
    assert response.headers["content-type"].startswith("text/calendar")
    assert response.body.endswith(b"END:VCALENDAR\r\n")
