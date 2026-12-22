from pyweb.http_query_pair_contract import *

def test_query_pairs():
    assert query_pairs('x=1&x=2&y=') == [('x','1'),('x','2'),('y','')]


def test_query_values():
    assert query_values('x=1&x=2','x') == ['1','2']


def test_query_single():
    assert query_single('x=1','x') == '1'


def test_query_duplicates():
    assert query_duplicates('x=1&x=2') == ['x']


def test_query_require_unique():
    assert query_require_unique('x=1') == {'x':'1'}


def test_query_select():
    assert query_select('x=1&y=2',['x']) == 'x=1'


def test_query_remove():
    assert query_remove('x=1&y=2',['x']) == 'y=2'


def test_query_append():
    assert query_append('x=1','x','2') == 'x=1&x=2'


def test_query_replace():
    assert query_replace('x=1&x=2','x','3') == 'x=3'


def test_query_canonical():
    assert query_canonical('z=2&a=1') == 'a=1&z=2'
