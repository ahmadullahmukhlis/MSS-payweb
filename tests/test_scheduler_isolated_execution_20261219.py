import pytest
from pyweb import scheduler_callback_isolation as m
def bad():raise OSError("failure")
def good():return 1

def test_validate_callbacks():
    with pytest.raises(ValueError):m.validate_callbacks({"a":None})

def test_run_isolated():
    r=m.run_isolated({"a":bad,"b":good},on_failure=lambda *a:bad());assert r["outcomes"][1].succeeded and len(r["hook_failures"])==1

def test_successful_names():
    assert m.successful_names(m.run_isolated({"a":good}))==("a",)

def test_failed_names():
    assert m.failed_names(m.run_isolated({"a":bad}))==("a",)

def test_failure_types():
    assert m.failure_types(m.run_isolated({"a":bad}))=={"OSError":1}

def test_execution_report():
    assert m.execution_report(m.run_isolated({"a":good}))["count"]==1

def test_require_successful():
    with pytest.raises(RuntimeError):m.require_successful(m.run_isolated({"a":bad}))

def test_select_callbacks():
    assert tuple(m.select_callbacks({"a":good,"b":bad},["b"]))==("b",)

def test_retry_failed():
    assert m.successful_names(m.retry_failed({"a":good},m.run_isolated({"a":bad}),confirmed=True))==("a",)

def test_run_selected():
    assert m.failed_names(m.run_selected({"a":good,"b":bad},["b"]))==("b",)
