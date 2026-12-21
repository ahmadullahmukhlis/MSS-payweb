from pyweb import ai_retrieval_evaluation as m
import pytest
hits=[{'id':'a'},{'id':'x'},{'id':'a'},{'id':'b'}]

def test_retrieval_hit_ids():
    assert m.retrieval_hit_ids(hits)==('a','x','a','b')

def test_retrieval_relevant_ids():
    assert m.retrieval_relevant_ids(['a','a'])=={'a'}

def test_retrieval_matched_ids():
    assert m.retrieval_matched_ids(hits,['a','b'])==('a','b')

def test_retrieval_missing_ids():
    assert m.retrieval_missing_ids(hits,['a','z'])==('z',)

def test_retrieval_first_rank():
    assert m.retrieval_first_rank(hits,['b'])==4

def test_retrieval_duplicate_ids():
    assert m.retrieval_duplicate_ids(hits)==('a',)

def test_retrieval_case_report():
    assert m.retrieval_case_report(hits,['a','b'],k=4)['precision_at_k']==0.5

def test_retrieval_case_reports():
    assert len(m.retrieval_case_reports([('q',['a'])],lambda q,limit:hits))==1

def test_retrieval_worst_cases():
    assert m.retrieval_worst_cases([{'recall_at_k':0.2}])==(0,)

def test_retrieval_require_quality():
    assert m.retrieval_require_quality([{'recall_at_k':1.0}])

