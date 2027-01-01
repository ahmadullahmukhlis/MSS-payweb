import pytest
from pyweb.services import Events

def test_dispatch_under_settled():
    events = Events()
    seen = []
    def fail(payload):
        raise RuntimeError("failure")
    events.listen("order.a", fail)
    events.listen("order.b", seen.append)
    events.listen("user.a", seen.append)
    with pytest.raises(ValueError):
        events.dispatch_under_settled("order.", 1, maximum=1)
    assert seen == []
    result = events.dispatch_under_settled("order.", 2)
    assert isinstance(result["order.a"]["errors"][0], RuntimeError)
    assert result["order.b"]["results"] == [(0, None)]
    assert seen == [2]
