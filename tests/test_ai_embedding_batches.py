import pytest
from pyweb.ai_embedding_batches import ingest

def test_batches():
    class Index:
        def __init__(self): self.rows=[]
        def put(self,*args): self.rows.append(args)
    index=Index()
    calls=[]
    def embed(texts):
        calls.append(texts)
        return [[1,0] for _ in texts]
    assert ingest(index,embed,[("a","one"),("b","two"),("c","three")],batch_size=2)==3
    assert calls==[["one","two"],["three"]]
    with pytest.raises(ValueError): ingest(index,lambda _:[],[("x","x")])
