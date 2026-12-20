import pytest
from pyweb import http_deprecation_metadata as m
from datetime import datetime,timezone,timedelta
START=datetime(2026,1,1,tzinfo=timezone.utc)
END=START+timedelta(days=10)

def test_parse_deprecation():
    assert m.parse_deprecation("@0").year==1970

def test_parse_sunset():
    assert m.parse_sunset(m.deprecation_headers(deprecated_at=START,sunset_at=END)["Sunset"])==END

def test_lifecycle_state():
    assert m.lifecycle_state(END,START,END)=="sunset"

def test_seconds_until_sunset():
    assert m.seconds_until_sunset(START,END)==864000

def test_deprecation_link():
    assert m.deprecation_link("https://example.com/docs").endswith('rel="deprecation"')

def test_migration_headers():
    assert "Link" in m.migration_headers(deprecated_at=START,documentation="https://example.com/docs")

def test_apply_deprecation():
    from starlette.responses import Response
    assert "deprecation" in m.apply_deprecation(Response(),deprecated_at=START).headers

def test_deprecation_summary():
    assert m.deprecation_summary(START,START,END)["state"]=="deprecated"

def test_is_deprecated():
    assert not m.is_deprecated(START-timedelta(seconds=1),START)

def test_is_sunset():
    assert m.is_sunset(END,START,END)
