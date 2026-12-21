import pytest
from pyweb.cache_bounded_lru import BoundedLRU

def cache():
    c=BoundedLRU(2)
    c.put("a",1)
    return c

def test_put_many():
    c=cache()
    assert c.put_many([("b",2),("c",3)])==(("a",1),)

def test_peek_many():
    c=cache();c.put("b",2)
    assert c.peek_many(["a","x"])=={"a":1}
    assert c.keys()==("a","b")

def test_missing():
    assert cache().missing_keys(["a","b","b"])==("b",)

def test_pop_oldest():
    assert cache().pop_oldest()==("a",1)

def test_pop_newest():
    c=cache();c.put("b",2)
    assert c.pop_newest()==("b",2)

def test_capacity():
    assert cache().remaining_capacity()==1

def test_replace():
    c=cache()
    assert not c.replace_existing("b",2)
    assert c.replace_existing("a",2)
    assert c.get("a")==2

def test_checkpoint():
    assert cache().checkpoint()=={"capacity":2,"entries":(("a",1),)}

def test_restore():
    c=cache()
    with pytest.raises(ValueError):
        c.restore({"capacity":2,"entries":[("a",1),("a",2)]})
    assert c.snapshot()==(("a",1),)

def test_clone():
    c=cache();other=c.clone();other.delete("a")
    assert c.contains("a") and not other.contains("a")
