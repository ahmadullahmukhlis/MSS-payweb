import pytest
from pyweb import broadcast_bounded_channel_retention as m
from unittest.mock import patch
def result():return {"selected":3,"deleted":2}
def auth():return {"actor":"operator","authorize":lambda actor,channel:actor=="operator"}

def test_validate_retention():
    with pytest.raises(ValueError):m.validate_retention("a",1,True)

def test_validate_result():
    with pytest.raises(ValueError):m.validate_result({"selected":1,"deleted":2})

def test_remaining_selected():
    assert m.remaining_selected(result())==1

def test_authorize_retention():
    with pytest.raises(PermissionError):m.authorize_retention("guest","a",lambda a,c:False)

def test_preview_retention():
    with patch.object(m,"prune_channel",return_value={"selected":3,"deleted":0}):assert m.preview_retention(None,"a",before=100,limit=3,**auth())["possibly_truncated"]

def test_prune_confirmed():
    with pytest.raises(PermissionError):m.prune_confirmed(None,"a",before=100,**auth())

def test_retention_summary():
    assert m.retention_summary([result(),result()])["deleted"]==4

def test_prune_batches():
    with patch.object(m,"prune_confirmed",side_effect=[{"selected":2,"deleted":2},{"selected":1,"deleted":1}]):assert len(m.prune_batches(None,"a",before=100,limit=2,confirmed=True,**auth()))==2

def test_prune_report():
    with patch.object(m,"prune_batches",return_value=(result(),)):assert m.prune_report(None,"a")["summary"]["deleted"]==2

def test_require_selected_deleted():
    with pytest.raises(RuntimeError):m.require_selected_deleted(result())
