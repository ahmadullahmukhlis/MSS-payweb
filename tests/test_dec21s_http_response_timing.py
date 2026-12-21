import asyncio
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import http_response_timing as t
def test_mapping(): assert t.timing_metrics_from_mapping({"db":2})==(("db",2),)
def test_merge():
    assert t.timing_merge({"a":1},{"b":2})=={"a":1,"b":2}
    with pytest.raises(ValueError): t.timing_merge({"a":1},{"a":2})
def test_select(): assert t.timing_select({"a":1,"b":2},"b")=={"b":2}
def test_exceeded(): assert t.timing_exceeded({"a":2},{"a":1})==("a",)
def test_async():
    async def job(): return 1
    clock=iter([0,.5]);assert asyncio.run(t.timed_async_call(job,clock=lambda:next(clock)))==(1,500)
def test_message(): assert t.timing_message({"type":"http.response.start"},{"db":2})["headers"]==[(b"server-timing",b"db;dur=2.000")]
def test_report(): assert t.timing_metric_report({"a":1,"b":3})[0]["share"]==.25
def test_threshold(): assert t.timing_with_threshold({"a":1,"b":3},2)=={"b":3}
def test_clock(): assert t.timing_clock_record("db",0,.5)=={"db":500}
def test_install():
    app=FastAPI()
    @app.get("/")
    def route(): return True
    assert TestClient(t.timing_install_metrics(app,lambda scope:{"db":2})).get("/").headers["server-timing"]=="db;dur=2.000"
