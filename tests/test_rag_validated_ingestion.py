import pytest
from pyweb.ai import RAG, VectorIndex

class Provider:
    def embed(self,text):
        raise AssertionError("Invalid data reached provider")

@pytest.mark.parametrize("key,text", [(None,"ok"),("x"*181,"ok"),(" ","ok"),("k",None),("k"," "),("k","é"*32769)])
def test_invalid_ingestion(key,text):
    index=VectorIndex(2)
    with pytest.raises(ValueError): RAG(Provider(),index).add(key,text)
    assert index.count()==0
