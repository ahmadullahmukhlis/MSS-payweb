import pytest
from pyweb.ai import RAG, VectorIndex

class Provider:
    def embed(self,text):
        raise AssertionError("Invalid batch reached provider")

@pytest.mark.parametrize("items", [[(" ","valid")],[("\ud800","valid")],[("key","\ud800")],[(str(i),"x"*65536) for i in range(17)]])
def test_invalid_batch(items):
    index=VectorIndex(2)
    with pytest.raises(ValueError): RAG(Provider(),index).add_many(items)
    assert index.count()==0

def test_snapshot():
    class Good:
        def embed(self,text): return [1,0]
    index=VectorIndex(2)
    assert RAG(Good(),index).add_many([("key","valid")])==1
