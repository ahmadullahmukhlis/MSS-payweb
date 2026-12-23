import pytest
from pyweb.vapor_schedule import *
def test_task():
    assert schedule_task_name("Daily")== "Daily"
def test_rate():
    assert schedule_rate(1)=="rate(1 minute)"
def test_event():
    assert schedule_event("Daily",60)["Properties"]["Enabled"] is False
def test_catalog():
    with pytest.raises(ValueError): schedule_catalog({"Daily":0})
def test_manifest():
    p=schedule_manifest(LambdaConfig("App"),{"Daily":60,"Hourly":5},enabled=["Daily"])["Resources"]["App"]["Properties"]
    assert p["Events"]["Daily"]["Properties"]["Enabled"] and not p["Events"]["Hourly"]["Properties"]["Enabled"]
def test_registry():
    assert "Daily" in schedule_registry({"Daily":lambda:True})
def test_dispatch():
    assert schedule_dispatch({"Daily":lambda:True},{"task":"Daily"})=={"completed":True,"task":"Daily"}
    with pytest.raises(ValueError): schedule_dispatch({"Daily":lambda:True},{"task":"Other"})
def test_handler():
    assert schedule_handler({"Daily":lambda:True})({"task":"Daily"},None)["completed"]
def test_digest():
    assert len(schedule_manifest_digest(LambdaConfig("App"),{"Daily":60}))==64
def test_require():
    with pytest.raises(ValueError): schedule_manifest_require_tasks(LambdaConfig("App"),{"Daily":60},{"Other":lambda:True})
