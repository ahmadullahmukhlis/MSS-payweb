import pytest
from pyweb.ai import RAG,VectorIndex

class Provider:
    def embed(self,text):return [1,0]

def test_selected_retrieval():
    index=VectorIndex(2)
    index.put("allowed",[1,0],"yes")
    index.put("private",[1,0],"no")
    rag=RAG(Provider(),index)
    assert [r["id"] for r in rag.retrieve_selected("q",["allowed"])]==["allowed"]
    with pytest.raises(ValueError):rag.retrieve_selected("q",["allowed","allowed"])
    with pytest.raises(ValueError):rag.retrieve_selected(" ",["allowed"])
    with pytest.raises(ValueError):rag.retrieve_selected("q",["allowed"],limit=True)
    with pytest.raises(ValueError):rag.retrieve_selected("q",["allowed"],min_score=2)
