from pyweb.ai import VectorIndex
from pyweb.ai_rag_context_byte_budget import BudgetedRAG
def test_budget():
    class Provider:
        def embed(self,text):return [1.,0.]
        def complete(self,messages):
            assert "small" in messages[1]["content"]
            assert "x"*100 not in messages[1]["content"]
            return "ok"
    index=VectorIndex(2)
    index.put("a",[1,0],"x"*200)
    index.put("b",[1,0],"small")
    assert BudgetedRAG(Provider(),index,max_context_bytes=100).answer("question")["sources"]==[{"id":"b","text":"small"}]
