
import pytest
from pyweb.services import Cache

def test_persistent_operations():
    c = Cache()
    c.put_forever("a", None)
    assert c.get_or_fail("a") is None
    assert c.ttl("a") == float("inf")
    assert not c.add_forever("a", 2)
    assert c.add_forever("b", 3)
    c.put("c", 4)
    assert c.persist("c")
    assert c.persistent_keys() == ("a", "b", "c")
    assert c.put_many_forever({"d": 5}) == 1
    assert c.remember_forever("d", lambda: 0) == 5
    assert c.remember_forever("e", lambda: 6) == 6
    assert c.swap("b", 10) == 3
    assert c.transform_existing("b", lambda v: v+1) == 11
    assert c.forget_if("b", lambda v: v==11)
    with pytest.raises(KeyError):
        c.get_or_fail("b")

def test_failed_transform_preserves_value():
    c = Cache()
    c.put_forever("a", [1])
    def fail(value):
        value.append(2)
        raise RuntimeError()
    with pytest.raises(RuntimeError):
        c.transform_existing("a", fail)
    assert c.get("a") == [1]
