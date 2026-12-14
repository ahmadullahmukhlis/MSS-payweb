from pyweb.ai import VectorIndex
from pyweb.ai_rag_no_evidence_fallback import EvidenceRAG
def test_no_evidence():
    class Provider:
        def embed(self,text):return [1,0]
        def complete(self,messages):raise AssertionError("No completion expected")
    assert EvidenceRAG(Provider(),VectorIndex(2)).answer("question")=={"answer":None,"sources":[],"status":"no_evidence"}
