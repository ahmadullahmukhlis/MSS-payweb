import pytest
from pyweb.services import Gate


def test_gate_closes_lazy_policy_and_recovers_evaluation_state():
    gate = Gate()
    closed = []
    def values():
        try:
            yield True
        finally:
            closed.append(True)
    def lazy(user):
        result = values()
        next(result)
        return result
    gate.define("read", lazy)
    with pytest.raises(TypeError, match="completed results"):
        gate.allows("read", object())
    assert closed == [True]
    gate.define("read", lambda user: True)
    assert gate.allows("read", object()) is True
    gate.define("read", lambda user: 1)
    assert gate.allows("read", object()) is False
