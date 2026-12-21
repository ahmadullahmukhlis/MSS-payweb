from pyweb import ai_vector_search_evaluation_metrics as m
import pytest
rows=[(['a','b'],['a']),(['x','b'],['b'])]

def test_ranking_false_positive_ids():
    assert m.ranking_false_positive_ids(['a','x'],['a'],2)==('x',)

def test_ranking_true_positive_ids():
    assert m.ranking_true_positive_ids(['a','x'],['a'],2)==('a',)

def test_ranking_f1():
    assert m.ranking_f1(['a','x'],['a','b'],2)==0.5

def test_ranking_case_reports():
    assert len(m.ranking_case_reports(rows,k=2))==2

def test_ranking_case_failures():
    assert m.ranking_case_failures([{'recall':0.2}])==(0,)

def test_ranking_require_recall():
    assert m.ranking_require_recall(m.ranking_case_reports(rows,k=2))

def test_ranking_metric_deltas():
    assert m.ranking_metric_deltas(m.ranking_report(['a'],['a'],1),m.ranking_report(['x'],['a'],1))['recall']==-1

def test_ranking_regression_gate():
    assert not m.ranking_regression_gate(m.ranking_report(['a'],['a'],1),m.ranking_report(['x'],['a'],1))['ready']

def test_ranking_worst_case():
    assert m.ranking_worst_case(m.ranking_case_reports(rows,k=2),metric='mrr')==1

def test_ranking_quality_report():
    assert m.ranking_quality_report(rows,k=2)['ready']
