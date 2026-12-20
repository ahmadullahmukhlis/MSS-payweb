import pytest
from pyweb.ai_retrieval_regression_gate import compare_retrieval
def good(q,limit): return [{'id':'a'}]
def bad(q,limit): return [{'id':'b'}]
def run(a=good,b=good,**kw):
    opts=dict(k=1);opts.update(kw)
    return compare_retrieval([('q',['a'])],a,b,**opts)

def test_unchanged():
    assert run()['ready']

def test_regression():
    assert not run(b=bad)['ready']

def test_improvement():
    assert run(a=bad)['delta']['mrr']==1

def test_failed_metrics():
    assert set(run(b=bad)['failed'])=={'precision_at_k','recall_at_k','mrr'}

def test_tolerance():
    assert run(b=bad,tolerances=dict.fromkeys(['precision_at_k','recall_at_k','mrr'],1))['ready']

def test_bad_tolerance():
    with pytest.raises(ValueError): run(tolerances={'mrr':0})

def test_empty_cases():
    with pytest.raises(ValueError): compare_retrieval([],good,bad)

def test_empty_labels():
    with pytest.raises(ValueError): compare_retrieval([('q',[])],good,bad)

def test_case_budget():
    with pytest.raises(ValueError): compare_retrieval([('q',['a'])]*2,good,bad,maximum=1)

def test_reusable_labels():
    assert compare_retrieval([('q',iter(['a']))],good,good,k=1)['ready']
