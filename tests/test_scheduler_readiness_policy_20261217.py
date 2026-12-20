import pytest
from pyweb import scheduler_dependency_readiness as m
def ready():return True
def blocked():return False

def test_validate_checks():
    assert m.validate_checks({"db":ready})=={"db":ready}

def test_check_outcomes():
    assert m.check_outcomes({"db":ready,"cache":blocked})=={"db":True,"cache":False}

def test_ready_dependencies():
    assert m.ready_dependencies({"a":True,"b":False})==("a",)

def test_blocked_dependencies():
    assert m.blocked_dependencies({"a":False})==("a",)

def test_readiness_report():
    assert m.readiness_report({"db":blocked})["blocked"]==("db",)

def test_require_ready():
    with pytest.raises(RuntimeError):
        m.require_ready({"db":blocked})

def test_guarded_named_task():
    calls=[];m.guarded_named_task(lambda:1,{"db":blocked},on_skip=calls.append)();assert calls[0]["blocked"]==("db",)

def test_any_ready():
    assert m.any_ready({"a":blocked,"b":ready})

def test_guarded_alternative_task():
    assert m.guarded_alternative_task(lambda:7,{"a":blocked,"b":ready})()==7

def test_combine_checks():
    with pytest.raises(ValueError):
        m.combine_checks({"a":ready},{"a":blocked})
