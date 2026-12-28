from datetime import datetime, timezone

import pytest
from fastapi import APIRouter, FastAPI
from pydantic import ValidationError

from pyweb.api_versioned_routers import VersionedAPI, sunset_header
from pyweb.scout_management_api import ConfirmedDeletion
from pyweb.security_policy_denial_observer import denial_record_chain


def test_sunset_registration_preserves_other_routes():
    app = FastAPI()
    api = VersionedAPI(app)
    for version in (1, 2):
        api.include(version, APIRouter(), sunset=datetime(2030 + version, 1, 1, tzinfo=timezone.utc))
    assert "2031" in sunset_header(app, "/api/v1/items")["Sunset"]
    assert "2032" in sunset_header(app, "/api/v2")["Sunset"]
    assert sunset_header(app, "/api/v10") == {}


def test_confirmed_deletion_rejects_trailing_data():
    ConfirmedDeletion(identities=["1"], digest="a" * 64)
    with pytest.raises(ValidationError):
        ConfirmedDeletion(identities=["1"], digest="a" * 64 + "!")


def test_isolated_recorder_does_not_starve_next_observer():
    events = []
    event = {"user_id": 1, "action": "read", "result": "denied"}

    def broken(row):
        row.clear()
        raise RuntimeError("offline")

    assert denial_record_chain(broken, events.append, isolate=True)(event) is False
    assert events == [event]
    with pytest.raises(ExceptionGroup):
        denial_record_chain(broken)(event)
