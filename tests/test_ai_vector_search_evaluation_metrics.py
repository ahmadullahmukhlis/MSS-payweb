from pyweb.ai import VectorIndex
from pyweb.ai_vector_search_evaluation_metrics import retrieval_metrics
def test_metrics():
    index=VectorIndex(2)
    index.put("a",[1,0],"one")
    index.put("b",[0,1],"two")
    metrics=retrieval_metrics(index,[([1,0],["a"]),([0,1],["a"])],limit=1)
    assert metrics=={"cases":2,"recall_at_k":0.5,"mrr_at_k":0.5}
