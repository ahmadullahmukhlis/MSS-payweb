import pytest
from pyweb import database_transactional_outbox_cleanup as m
from unittest.mock import patch

def test_validate_cleanup_limit():
    with pytest.raises(ValueError):
        m.validate_cleanup_limit(True)

def test_preview_cleanup():
    with patch.object(m,"cleanup",return_value={"selected":3,"deleted":0}) as p:assert m.preview_cleanup(None,None,None)["selected"]==3;p.assert_called_once_with(None,None,None,limit=100,confirm=False)

def test_validate_cleanup_result():
    with pytest.raises(ValueError):
        m.validate_cleanup_result({"selected":1,"deleted":2})

def test_remaining_selected():
    assert m.remaining_selected({"selected":3,"deleted":1})==2

def test_cleanup_complete():
    assert m.cleanup_complete({"selected":2,"deleted":2})

def test_execute_cleanup():
    with pytest.raises(PermissionError):
        m.execute_cleanup(None,None,None)

def test_cleanup_summary():
    assert m.cleanup_summary([{"selected":2,"deleted":1}])["remaining_selected"]==1

def test_cleanup_batches():
    with patch.object(m,"execute_cleanup",side_effect=[{"selected":2,"deleted":2},{"selected":0,"deleted":0}]):assert len(m.cleanup_batches(None,None,None,limit=2,confirmed=True))==2

def test_cleanup_report():
    with patch.object(m,"cleanup_batches",return_value=({"selected":1,"deleted":1},)):assert m.cleanup_report(None,None,None)["summary"]["deleted"]==1

def test_require_cleanup_complete():
    with pytest.raises(RuntimeError):
        m.require_cleanup_complete({"selected":2,"deleted":1})
