from pyweb.url_components import query_first, query_last, query_has, query_all_keys, query_grouped, query_reject_keys, query_rename, query_map_values, query_unique_pairs, query_defaults

def test_query_first():
    assert query_first('/?x=1&x=2','x') == '1'

def test_query_last():
    assert query_last('/?x=1&x=2','x') == '2'

def test_query_has():
    assert query_has('/?x=','x') == True

def test_query_all_keys():
    assert query_all_keys('/?x=1&y=2&x=3') == ('x','y')

def test_query_grouped():
    assert query_grouped('/?x=1&x=2') == {'x':['1','2']}

def test_query_reject_keys():
    assert query_reject_keys('/?x=1&y=2',['x']) == '/?y=2'

def test_query_rename():
    assert query_rename('/?x=1&x=2','x','y') == '/?y=1&y=2'

def test_query_map_values():
    assert query_map_values('/?x=a&x=b','x',str.upper) == '/?x=A&x=B'

def test_query_unique_pairs():
    assert query_unique_pairs('/?x=1&x=1&x=2') == (('x','1'),('x','2'))

def test_query_defaults():
    assert query_defaults('/?x=1',x='2',y='3') == '/?x=1&y=3'
