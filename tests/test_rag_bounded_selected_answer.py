import pytest
from pyweb.ai import RAG,VectorIndex

def test_selected_answer():
    class Provider:
        calls=0
        def embed(self,text):return [1,0]
        def complete(self,messages):
            self.calls+=1
            assert "private" not in messages[-1]["content"]
            return "answer"
    p=Provider()
    index=VectorIndex(2)
    index.put("public",[1,0],"evidence")
    index.put("secret",[1,0],"private")
    rag=RAG(p,index)
    result=rag.answer_selected("q",["public"])
    assert result["answer"]=="answer"
    assert [s["id"] for s in result["sources"]]==["public"]
    assert rag.answer_selected("q",["public"],context_bytes=2)=={"answer":None,"sources":[]}
    assert p.calls==1
    with pytest.raises(ValueError):rag.answer_selected("q",["public"],context_bytes=True)
