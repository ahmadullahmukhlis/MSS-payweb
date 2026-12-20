from pyweb.cache_namespace import scoped_key
def test_key():
    assert scoped_key('a','b')==scoped_key('a','b')
    assert scoped_key('a','b')!=scoped_key('b','a')
    assert scoped_key('a','b:c')!=scoped_key('a','b','c')
    assert scoped_key('a',version=1)!=scoped_key('a',version=2)
    assert len(scoped_key('a'))==70
