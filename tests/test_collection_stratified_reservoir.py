from random import Random
import pytest
from pyweb.collection_bounded_selection import stratified_reservoir_items

def test_per_group_and_reproducible():
    options={"group":lambda x:x%2,"max_groups":2,"max_selected":6}
    a=stratified_reservoir_items(range(100),3,rng=Random(7),**options)
    b=stratified_reservoir_items(range(100),3,rng=Random(7),**options)
    assert a==b and all(len(v)==3 for v in a.values())
    assert all(tuple(sorted(v))==v and all(x%2==k for x in v) for k,v in a.items())

def test_group_and_input_limits():
    with pytest.raises(ValueError):stratified_reservoir_items(range(3),1,group=lambda x:x,max_groups=2)
    with pytest.raises(ValueError):stratified_reservoir_items(range(3),1,group=lambda x:0,max_items=2)
    with pytest.raises(ValueError):stratified_reservoir_items([],10,group=lambda x:0,max_selected=1)
