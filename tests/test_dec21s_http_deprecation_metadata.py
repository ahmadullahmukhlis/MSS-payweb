import pytest
from datetime import datetime,timezone,timedelta
from fastapi import HTTPException
from starlette.responses import Response
from pyweb import http_deprecation_metadata as d
T=datetime(2026,1,1,tzinfo=timezone.utc);S=T+timedelta(days=1)
def doc(): return d.lifecycle_document(T,S)
def test_document(): assert doc()["sunset_at"]==S.isoformat()
def test_from(): assert d.lifecycle_from_document(doc())["deprecated_at"]==T
def test_inventory(): assert d.lifecycle_inventory({"v1":doc()})["v1"]["sunset_at"]==S
def test_states(): assert d.lifecycle_states({"v1":doc()},T)=={"v1":"deprecated"}
def test_counts(): assert d.lifecycle_counts({"v1":doc()},S)=={"sunset":1}
def test_next(): assert d.lifecycle_next_sunset({"v1":doc()},T)==S
def test_require():
    with pytest.raises(HTTPException) as e: d.lifecycle_require_active(S,T,S)
    assert e.value.status_code==410
def test_response(): assert "sunset" in d.lifecycle_response(Response(),doc()).headers
def test_guard(): assert d.lifecycle_guard(doc(),lambda:T)()
def test_headers(): assert d.lifecycle_headers_from_response(d.lifecycle_response(Response(),doc()))["sunset_at"]==S
