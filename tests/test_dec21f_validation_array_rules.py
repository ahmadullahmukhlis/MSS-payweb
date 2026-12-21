from pyweb.validation_array_cardinality import array_exact,array_nonempty,array_distinct,array_contains_all,array_contains_any,array_matches_count,array_tuple_rules,array_sorted,array_invalid_indices,array_require

def test_array_exact():
    assert array_exact([1,2],2)

def test_array_nonempty():
    assert not array_nonempty([])

def test_array_distinct():
    assert not array_distinct([{'id':1},{'id':1}],key=lambda x:x['id'])

def test_array_contains_all():
    assert array_contains_all([1,2],[2,1])

def test_array_contains_any():
    assert not array_contains_any([1],[2,3])

def test_array_matches_count():
    assert array_matches_count([1,2,3],lambda v:v%2==1,minimum=2,maximum=2)

def test_array_tuple_rules():
    assert array_tuple_rules([1,'a'],[lambda x:type(x) is int,lambda x:isinstance(x,str)])

def test_array_sorted():
    assert not array_sorted([1,1],strict=True)

def test_array_invalid_indices():
    assert array_invalid_indices([1,0,2],lambda x:x>0)==(1,)

def test_array_require():
    assert array_require([1],minimum=1)==(1,)
