import pytest
from pyweb.ai_retrieval_rank_fusion import fuse_rankings
def ids(rows,**kw): return [r['id'] for r in fuse_rankings(rows,**kw)]

def test_single_ranking():
    assert ids([['b','a']])==['b','a']

def test_consensus():
    assert ids([['a','b'],['c','b']])[0]=='b'

def test_tie_order():
    assert ids([['b'],['a']])==['a','b']

def test_score():
    assert fuse_rankings([['a']],constant=1)[0]['score']==.5

def test_limit():
    assert ids([['a','b']],limit=1)==['a']

def test_empty_sources():
    with pytest.raises(ValueError): fuse_rankings([])

def test_empty_ranking():
    assert fuse_rankings([[]])==[]

def test_duplicate():
    with pytest.raises(ValueError): fuse_rankings([['a','a']])

def test_bounded_ranking():
    with pytest.raises(ValueError): fuse_rankings([['a','b']],maximum=1)

def test_bounded_sources():
    with pytest.raises(ValueError): fuse_rankings([[]]*17)
