from datetime import datetime, timedelta, timezone
from pyweb.notification_read_state import ReadState

def test_read_latency():
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    state = ReadState(start)
    assert state.read_latency_seconds is None
    assert state.mark_read(start + timedelta(seconds=5)).read_latency_seconds == 5
    assert state.mark_read(start).mark_unread().read_latency_seconds is None
