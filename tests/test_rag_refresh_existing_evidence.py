import pytest
from pyweb.ai import RAG
def test_refresh():
    class P:
        def embed(self,text):return [1,0]
    class I:
        def replace_if_text(self,key,expected,vector,text):
            return (key,expected,vector,text)==("a","old",[1,0],"new")
    rag=RAG(P(),I())
    assert rag.refresh_reference("a","old","new")
    assert not rag.refresh_reference("a","wrong","new")
    with pytest.raises(ValueError):rag.refresh_reference("a","old"," ")
