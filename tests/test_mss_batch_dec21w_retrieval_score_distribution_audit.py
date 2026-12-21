from pyweb import ai_retrieval_score_threshold as m
import pytest
rows=[{'id':'a','text':'A','score':0.75},{'id':'b','text':'B','score':0.25}]

def test_score_values():
    assert m.score_values(rows)==(0.75,0.25)

def test_score_minimum():
    assert m.score_minimum(rows)==0.25

def test_score_maximum():
    assert m.score_maximum(rows)==0.75

def test_score_mean():
    assert m.score_mean(rows)==0.5

def test_score_median():
    assert m.score_median(rows)==0.5

def test_score_rejected_ids():
    assert m.score_rejected_ids(rows,0.5)==('b',)

def test_score_accepted_ids():
    assert m.score_accepted_ids(rows,0.5)==('a',)

def test_score_acceptance_ratio():
    assert m.score_acceptance_ratio(rows,0.5)==0.5

def test_score_require_margin():
    assert m.score_require_margin(rows,0.5)==0.5

def test_score_distribution_report():
    assert m.score_distribution_report(rows,0.5)['mean']==0.5
