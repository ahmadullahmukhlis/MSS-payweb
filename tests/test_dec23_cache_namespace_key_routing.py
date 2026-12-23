import pytest
from pyweb import cache_namespace as c


def test_rotation_and_partition_routing():
    one = c.scoped_key("app","item",version=1)
    two = c.scoped_key("app","item",version=2)
    other = c.scoped_key("app","other")
    assert c.scoped_key_candidates("app",["item"],current=2,previous=[1]) == (two,one)
    assert c.scoped_key_version_match(one,"app",["item"],[1,2]) == 1
    assert c.scoped_key_version_match(other,"app",["item"],[1,2]) is None
    assert c.scoped_key_rotation("app",[["item"]],old_version=1,new_version=2) == {one:two}
    grouped = c.scoped_key_group_by_partition([one,two,other],4)
    assert set(key for keys in grouped.values() for key in keys) == {one,two,other}
    assert sum(c.scoped_key_partition_counts([one,two,other],4).values()) == 3
    assert one in grouped[c.scoped_key_bucket(one,4)]
    node = c.scoped_key_rendezvous(one,["a","b"])
    assert node == c.scoped_key_rendezvous(one,["b","a"])
    routes = c.scoped_key_route_many([one,two],["a","b"])
    assert routes[one] == node
    changes = c.scoped_key_route_changes([one,two],["a"],["b"])
    assert changes == {one:("a","b"),two:("a","b")}
    assert c.scoped_key_inventory_difference([one,two],[two,other]) == {"added":(other,),"removed":(one,),"unchanged":(two,)}
    with pytest.raises(ValueError):
        c.scoped_key_candidates("app",["item"],current=1,previous=[1])
    with pytest.raises(ValueError):
        c.scoped_key_rotation("app",[["item"]],old_version=1,new_version=1)
    with pytest.raises(ValueError):
        c.scoped_key_rendezvous(one,["a","a"])
