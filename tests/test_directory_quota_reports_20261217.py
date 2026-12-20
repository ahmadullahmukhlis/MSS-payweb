import pytest
from pyweb import storage_directory_usage_budget as m
from unittest.mock import patch
def usage():return {"files":3,"bytes":20,"truncated":False}

def test_validate_usage():
    with pytest.raises(ValueError):
        m.validate_usage({"files":True,"bytes":2,"truncated":False})

def test_mean_file_size():
    assert m.mean_file_size({"files":2,"bytes":20,"truncated":False})==10

def test_remaining_bytes():
    assert m.remaining_bytes(usage(),25)==5

def test_remaining_files():
    assert m.remaining_files(usage(),5)==2

def test_quota_status():
    assert not m.quota_status(usage(),max_bytes=19,max_files=4)["within_quota"]

def test_require_quota():
    with pytest.raises(ValueError):
        m.require_quota(usage(),max_bytes=10,max_files=5)

def test_can_accept_file():
    assert not m.can_accept_file(usage(),5,max_bytes=25,max_files=3)

def test_usage_changes():
    assert m.usage_changes(usage(),{**usage(),"bytes":25})["bytes"]==5

def test_quota_report():
    with patch.object(m,"directory_usage",return_value=usage()):assert m.quota_report(None,max_bytes=30,max_files=5)["quota"]["within_quota"]

def test_require_directory_capacity():
    with patch.object(m,"directory_usage",return_value=usage()),pytest.raises(ValueError):m.require_directory_capacity(None,size=11,max_bytes=30,max_files=5)
