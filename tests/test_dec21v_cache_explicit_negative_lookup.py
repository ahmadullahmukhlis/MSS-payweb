import pytest
from pyweb.cache_explicit_negative_lookup import (
    NegativeLookup, negative_entry, negative_decode, negative_key_inventory,
    negative_states, negative_missing, negative_lookup_checked, negative_batch_load,
    negative_refresh_batch, negative_require_cached, negative_report,
)
class Cache:
    def __init__(self):
        self.values = {}
    def get(self, key):
        return self.values.get(key)
    def put(self, key, value, *args, **kwargs):
        self.values[key] = value
    def forget(self, key):
        self.values.pop(key, None)

def lookup():
    return NegativeLookup(Cache())

def test_entry():
    assert negative_entry(None)["value"] is None

def test_decode():
    assert negative_decode({"kind":"negative-lookup-v1", "value":2, "extra":1}) == ("absent", None)

def test_keys():
    assert negative_key_inventory(["a","a"]) == ("a",)

def test_states():
    assert negative_states(lookup(), ["x"]) == {"x":"absent"}

def test_missing():
    obj = lookup()
    obj.cache.values["a"] = negative_entry(None)
    assert negative_missing(obj, ["a","b"]) == ("b",)

def test_checked():
    obj = lookup()
    obj.cache.values["a"] = negative_entry(0)
    assert negative_lookup_checked(obj,"a",lambda _: 99) == 0

def test_batch_invalid_before_writes():
    obj = lookup()
    with pytest.raises(ValueError):
        negative_batch_load(obj, ["a","b"], lambda _: {"a":1})
    assert obj.cache.values == {}

def test_refresh():
    obj = lookup()
    obj.cache.values["a"] = negative_entry(1)
    assert negative_refresh_batch(obj, ["a"], lambda _: {"a":2}) == {"a":2}

def test_require():
    with pytest.raises(KeyError):
        negative_require_cached(lookup(), ["a"])

def test_report():
    assert negative_report(lookup(), ["a"])["absent"] == ("a",)
