from pyweb.ai_retrieval_evaluation import evaluate
import pytest

def test_metrics():
    result=evaluate([("x",{"a","b"})],lambda q,limit:[{"id":"z"},{"id":"a"},{"id":"a"}],k=3)
    assert result=={"precision_at_k":1/3,"recall_at_k":.5,"mrr":.5}
    with pytest.raises(ValueError): evaluate([],lambda *a:[])
