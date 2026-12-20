import pytest
from pyweb.ai_embedding_deduplicated_batch import embed_unique
def test_chunks():
    calls=[]
    def provider(rows):
        calls.append(rows[:])
        return [[len(t)] for t in rows]
    assert embed_unique(provider,["a","bb","ccc","a"],dimension=1,batch_size=2)==[[1],[2],[3],[1]]
    assert calls==[["a","bb"],["ccc"]]
def test_default():
    calls=[]
    def provider(rows):
        calls.append(rows)
        return [[1] for _ in rows]
    embed_unique(provider,["a","b"],dimension=1)
    assert calls==[["a","b"]]
def test_empty():
    assert embed_unique(lambda _:pytest.fail("provider called"),[],dimension=1,batch_size=1)==[]
def test_independent_vectors():
    a,b=embed_unique(lambda _: [[1]],["a","a"],dimension=1,batch_size=1)
    a[0]=2
    assert b==[1]
def test_short_chunk():
    with pytest.raises(ValueError): embed_unique(lambda _:[],["a"],dimension=1,batch_size=1)
def test_invalid_later_chunk():
    with pytest.raises(ValueError): embed_unique(lambda rows:[[1]] if rows==["a"] else [[float("nan")]],["a","b"],dimension=1,batch_size=1)
@pytest.mark.parametrize("size",[0,True,1001,1.5])
def test_invalid_size(size):
    with pytest.raises(ValueError): embed_unique(lambda _:pytest.fail("provider called"),["a"],dimension=1,batch_size=size)
