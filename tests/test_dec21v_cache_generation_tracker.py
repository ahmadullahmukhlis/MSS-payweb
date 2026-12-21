import pytest
from pyweb.cache_generation_tracker import GenerationTracker as G
def tracker():
    g=G();g.advance("a");return g
def test_checkpoint(): assert tracker().checkpoint()=={"generations":{"a":1}}
def test_merge():
    g=tracker();assert g.merge_checkpoint({"generations":{"a":0,"b":2}})=={"b":2} and g.current("a")==1
def test_from(): assert G.from_checkpoint({"generations":{"a":2}}).current("a")==2
def test_clone():
    g=tracker();g.clone().advance("a");assert g.current("a")==1
def test_advance_by(): assert tracker().advance_by("a",3)==4
def test_many(): assert tracker().advance_to_many({"a":3})=={"a":3}
def test_behind(): assert tracker().behind({"generations":{"a":2}})==("a",)
def test_ahead(): assert tracker().ahead({"generations":{}})==("a",)
def test_at_least(): assert tracker().current_at_least("a",1)
def test_selected():
    g=tracker();assert g.advance_selected(["a"],{"a":0}) is None
    assert g.advance_selected(["a"],{"a":1})=={"a":2}
