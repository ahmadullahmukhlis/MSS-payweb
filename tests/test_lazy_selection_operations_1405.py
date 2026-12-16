from pyweb.collections import LazyCollection
import pytest

@pytest.mark.parametrize("method,args,expected",[
 ("where",("n",2),[{"n":2}]),
 ("where_in",("n",[1,3]),[{"n":1},{"n":3}]),
 ("where_not_in",("n",[2]),[{"n":1},{"n":3}]),
 ("prepend",({"n":0},),[{"n":0},{"n":1},{"n":2},{"n":3}]),
 ("append",({"n":4},),[{"n":1},{"n":2},{"n":3},{"n":4}]),
])
def test_selection(method,args,expected):
    stream=LazyCollection({"n":i} for i in range(1,4))
    assert getattr(stream,method)(*args).all()==expected
