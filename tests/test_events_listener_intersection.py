import pytest
from pyweb.services import Events

def test_common_listeners():
    bus = Events()
    shared = lambda value: value
    other = lambda value: None
    bus.listen("a", shared)
    bus.listen("a", shared)
    bus.listen("a", other)
    bus.listen("b", shared)
    assert bus.common_listeners(["a", "b"]) == (shared,)
    assert bus.common_listeners(["a", "missing"]) == ()
    assert bus.common_listeners(["a"]) == (shared, other)

@pytest.mark.parametrize("names", [[], ["a","a"], [" "], "a"])
def test_invalid_selection(names):
    with pytest.raises(ValueError):
        Events().common_listeners(names)
