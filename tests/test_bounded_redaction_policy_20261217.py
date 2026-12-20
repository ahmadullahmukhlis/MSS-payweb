import pytest
from pyweb import security_sensitive_field_redaction as m

def test_normalize_field_names():
    assert m.normalize_field_names([" Token "])==frozenset({"token"})

def test_sensitive_field():
    assert m.sensitive_field("PASSWORD",["password"])

def test_bounded_redact():
    assert m.bounded_redact({" TOKEN ":"secret","items":[1]})=={" TOKEN ":"[REDACTED]","items":[1]}

def test_redact_json():
    assert "hidden" not in m.redact_json({"token":"hidden"})

def test_redact_records():
    assert m.redact_records([{"password":"x"}])==({"password":"[REDACTED]"},)

def test_redact_headers():
    assert m.redact_headers({"Authorization":"abc"})["Authorization"]=="[REDACTED]"

def test_redact_query():
    assert m.redact_query([("token","x"),("q","a")])==(("token","[REDACTED]"),("q","a"))

def test_redaction_counts():
    assert m.redaction_counts({"password":"x"})["redacted"]==1

def test_redact_selected():
    assert m.redact_selected({"x":1,"y":2},["x"])=={"x":1}

def test_require_redaction_budget():
    with pytest.raises(ValueError):
        m.require_redaction_budget({"a":"hello"},maximum_bytes=2)
