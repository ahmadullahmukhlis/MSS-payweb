import pytest
from pyweb.telescope_trace import TraceReader

def test_policy_is_checked_before_database():
    reader = TraceReader(None, lambda principal, correlation: False)
    with pytest.raises(PermissionError):
        reader.get("guest", "a"*32)
    with pytest.raises(ValueError):
        reader.get("guest", "bad")

def test_policy_requires_literal_true():
    reader = TraceReader(None, lambda *args: "yes")
    with pytest.raises(PermissionError):
        reader.get("guest", "a"*32)
