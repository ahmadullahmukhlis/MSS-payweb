from datetime import datetime, timezone, timedelta
import pytest
from pyweb.event_envelope_codec import (
    EventEnvelope, envelope_index, envelope_select, envelope_window,
    envelope_documents, envelope_load_documents, envelope_inventory_digest,
    envelope_merge, envelope_replay_authorized, envelope_replay_handlers,
    envelope_inventory_report,
)

def row(name="created"):
    return EventEnvelope.build(name, {"id": 1})

def test_index():
    event = row()
    assert envelope_index([event, event]) == {event.event_id: event}

def test_select():
    event = row()
    assert envelope_select([event], ["other"]) == ()

def test_window():
    event = row()
    at = event.occurred_datetime()
    assert envelope_window([event], at, at + timedelta(seconds=1)) == (event,)

def test_documents():
    event = row()
    assert envelope_documents([event]) == (event.as_dict(),)

def test_load():
    event = row()
    assert envelope_load_documents([event.as_dict()])[0].event_id == event.event_id

def test_digest():
    a, b = row(), row()
    assert envelope_inventory_digest([a,b]) == envelope_inventory_digest([b,a])

def test_merge():
    event = row()
    assert envelope_merge([event], [event]) == (event,)

def test_authorization_before_replay():
    called = []
    with pytest.raises(PermissionError):
        envelope_replay_authorized([row()], called.append, actor="a", authorize=lambda *_: False)
    assert called == []

def test_handlers_missing():
    with pytest.raises(ValueError):
        envelope_replay_handlers([row()], {})

def test_report():
    assert envelope_inventory_report([])["count"] == 0
