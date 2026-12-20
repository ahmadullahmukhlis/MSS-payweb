import pytest
from pyweb import log_context as m

def test_context_value():
    with m.log_context(worker="a"):
        assert m.context_value("worker")=="a"

def test_context_has():
    with m.log_context(worker=None):
        assert m.context_has("worker")

def test_context_select():
    with m.log_context(worker="a",attempt=2):
        assert m.context_select("attempt")=={"attempt":2}

def test_context_missing():
    assert m.context_missing("unknown")==("unknown",)

def test_without_context_fields():
    with m.log_context(worker="a"):
        with m.without_context_fields("worker"):
            assert not m.context_has("worker")
        assert m.context_has("worker")

def test_isolated_log_context():
    with m.log_context(worker="a"):
        with m.isolated_log_context(attempt=2):
            assert m.current_context()=={"attempt":2}
        assert m.current_context()=={"worker":"a"}

def test_context_snapshot():
    with m.log_context(worker="a"):
        assert m.context_snapshot()==(("worker","a"),)

def test_restore_log_context():
    with m.log_context(worker="a"):
        saved=m.context_snapshot()
    with m.restore_log_context(saved):
        assert m.current_context()=={"worker":"a"}

def test_context_json():
    with m.log_context(z=1,a=2):
        assert m.context_json()=='{"a":2,"z":1}'

def test_context_size():
    with m.log_context(worker="é"):
        assert m.context_size()==len('{"worker":"é"}'.encode("utf-8"))
