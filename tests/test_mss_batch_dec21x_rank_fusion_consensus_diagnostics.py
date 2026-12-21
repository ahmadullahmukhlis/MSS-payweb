from pyweb import ai_retrieval_rank_fusion as m
import pytest
rows=[['a','b'],['b','c']]

def test_rank_source_count():
    assert m.rank_source_count(rows)==2

def test_rank_candidate_ids():
    assert m.rank_candidate_ids(rows)==('a','b','c')

def test_rank_unique_candidates():
    assert m.rank_unique_candidates(rows)==('a','c')

def test_rank_missing_sources():
    assert m.rank_missing_sources(rows,'a')==(1,)

def test_rank_mean_positions():
    assert m.rank_mean_positions(rows)['b']==1.5

def test_rank_worst_positions():
    assert m.rank_worst_positions(rows)['b']==2

def test_rank_coverage():
    assert m.rank_coverage(rows)['a']==0.5

def test_rank_intersection():
    assert m.rank_intersection(rows)==('b',)

def test_rank_prefix_inventory():
    assert m.rank_prefix_inventory(rows,1)==(('a',),('b',))

def test_fusion_consensus_report():
    assert m.fusion_consensus_report(rows)['selected'][0]['id']=='b'
