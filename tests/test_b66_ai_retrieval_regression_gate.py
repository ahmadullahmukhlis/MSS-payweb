
import pytest
from pyweb.ai_retrieval_regression_gate import compare_retrieval
def good(q,limit): return [{"id":"a"}]
@pytest.mark.parametrize("labels", [[" "],["x"*257],["x\n"],b"a"])
def test_invalid_labels(labels):
    with pytest.raises(ValueError): compare_retrieval([("q",labels)],good,good,k=1)
@pytest.mark.parametrize("result", [None,{},{"id":1},{"id":" "},{"id":"x"*257}])
def test_invalid_result(result):
    with pytest.raises(ValueError): compare_retrieval([("q",["a"])],good,lambda q,limit:[result],k=1)
def test_invalid_cutoff_no_provider_call():
    def never(*args,**kwargs): raise AssertionError("provider called")
    with pytest.raises(ValueError): compare_retrieval([("q",["a"])],never,never,k=True)
