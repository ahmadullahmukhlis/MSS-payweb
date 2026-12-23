from pyweb.collection_multiset_operations import *

def test_bag_shortages():
    assert bag_shortages(["a"],["a","a","b"])=={"a":1,"b":1}

def test_bag_surpluses():
    assert bag_surpluses(["a","b"],["a"])=={"b":1}

def test_bag_reconcile():
    assert bag_reconcile(["a","a"],["a","b"])=={"shortages":{"b":1},"surpluses":{"a":1},"matched":{"a":1}}

def test_bag_require_counts():
    assert bag_require_counts(["a","a"],{"a":2})=={"a":2}

def test_bag_scale():
    assert bag_scale(["a","a"],3)=={"a":6}

def test_bag_expand():
    assert bag_expand({"a":2,"b":1})==["a","a","b"]

def test_bag_jaccard():
    assert bag_jaccard(["a","a"],["a","b"])==1/3

def test_bag_top():
    assert bag_top(["a","b","a"],1)==(("a",2),)

def test_bag_unique_items():
    assert bag_unique_items(["a","b","a"])==("b",)

def test_bag_partition():
    assert bag_partition(["a","a","b"])=={"frequent":{"a":2},"rare":{"b":1}}
