import pytest
from pyweb import ai_vector_search_evaluation_metrics as m

def test_ranked_ids():
    assert m.ranked_ids(["a","a","b"],3)==("a","b")

def test_precision_at_k():
    assert m.precision_at_k(["a","b"],{"a"},2)==.5

def test_recall_at_k():
    assert m.recall_at_k(["a"],{"a","b"},2)==.5

def test_hit_at_k():
    assert not m.hit_at_k(["a"],{"b"},1)

def test_reciprocal_rank():
    assert m.reciprocal_rank(["a","b"],{"b"},2)==.5

def test_average_precision():
    assert m.average_precision(["a","b"],{"b"},2)==.5

def test_ndcg_at_k():
    assert m.ndcg_at_k(["a"],{"a"},1)==1.0

def test_missed_relevant():
    assert m.missed_relevant(["a"],{"a","b"},1)=={"b"}

def test_ranking_report():
    assert m.ranking_report(["a"],{"a"},1)["map"]==1

def test_evaluate_rankings():
    assert m.evaluate_rankings([(["a"],{"a"}),(["b"],{"a"})],1)["hit"]==.5
