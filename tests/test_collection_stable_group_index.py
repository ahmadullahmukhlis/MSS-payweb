from pyweb.collection_stable_group_index import GroupIndex
def g(): return GroupIndex([1,2,3,4,5],lambda x:x%2)
def test_keys(): assert g().keys()==(1,0)
def test_group(): assert g().group(1)==(1,3,5)
def test_count(): assert g().count(3)==0
def test_counts(): assert g().counts()=={1:3,0:2}
def test_first(): assert g().first(0)==2
def test_last(): assert g().last(0)==4
def test_map(): assert g().map_groups(sum)=={1:9,0:6}
def test_filter(): assert g().filter_keys(bool)==(1,)
def test_flatten(): assert g().flatten()==(1,3,5,2,4)
def test_largest(): assert g().largest()==1
