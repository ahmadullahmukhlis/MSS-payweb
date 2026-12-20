import pytest
from pyweb import storage_disk_capacity_probe as m
from unittest.mock import patch
def sample():return {"total":100,"used":70,"free":20,"ready":True}

def test_validate_capacity():
    assert m.validate_capacity(sample())["free"]==20

def test_usage_ratio():
    assert m.usage_ratio(sample())==.7

def test_reserved_bytes():
    assert m.reserved_bytes(sample())==10

def test_usable_after_reserve():
    assert m.usable_after_reserve(sample(),5)==15

def test_can_store():
    assert not m.can_store(sample(),20,reserve=1)

def test_require_capacity():
    with pytest.raises(OSError):
        m.require_capacity(sample(),21)

def test_capacity_changes():
    assert m.capacity_changes(sample(),{**sample(),"free":15})["free"]==-5

def test_capacity_report():
    with patch.object(m,"capacity",return_value=sample()):assert m.capacity_report(None,reserve=5)["usable_bytes"]==15

def test_probe_disks():
    with patch.object(m,"capacity_report",return_value=sample()):assert m.probe_disks({"a":None})=={"a":sample()}

def test_insufficient_disks():
    assert m.insufficient_disks({"a":sample()},21)==("a",)
