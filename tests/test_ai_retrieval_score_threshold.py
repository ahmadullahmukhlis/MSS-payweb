from pyweb.ai import VectorIndex
from pyweb.ai_retrieval_score_threshold import ThresholdIndex
def test_threshold():
    index=ThresholdIndex(VectorIndex(2),threshold=0.8)
    index.put("relevant",[1,0],"a")
    index.put("other",[0,1],"b")
    assert [r["id"] for r in index.search([1,0])]==["relevant"]
