import pytest
from pyweb.services import Gate

def test_alias_cycle_detected_after_redefinition():
    gate = Gate()
    gate.define("read", lambda user: True)
    gate.define_alias("view", "read")
    gate.define("read", lambda user: gate.allows("view", user))
    with pytest.raises(RuntimeError, match="Cyclic gate"):
        gate.allows("view", None)
    gate.define("read", lambda user: True)
    assert gate.allows("view", None)

def test_recursive_callback_cannot_authorize():
    gate = Gate()
    gate.define("read", lambda user: gate.allows("read", user))
    with pytest.raises(RuntimeError, match="Cyclic gate"):
        gate.authorize("read", None)

def test_nested_distinct_abilities_are_supported():
    gate = Gate()
    gate.define("read", lambda user: True)
    gate.define("write", lambda user: False)
    gate.define_any_of("access", ["read", "write"])
    assert gate.allows("access", None)

def test_evaluation_state_resets_after_callback_failure():
    gate = Gate()
    def fail(user):
        raise ValueError("failure")
    gate.define("read", fail)
    with pytest.raises(ValueError):
        gate.allows("read", None)
    gate.define("read", lambda user: True)
    assert gate.allows("read", None)
