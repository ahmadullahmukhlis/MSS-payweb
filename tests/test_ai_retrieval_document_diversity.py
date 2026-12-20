import pytest
from pyweb.ai_retrieval_document_diversity import diverse_hits
def hit(id='a',doc='x',score=.8): return dict(id=id,document=doc,score=score)
def ids(rows,**kw): return [r['id'] for r in diverse_hits(rows,**kw)]

def test_rank():
    assert ids([hit('a',score=.1),hit('b','y',.9)])==['b','a']

def test_document_quota():
    assert ids([hit(),hit('b',score=.7)])==['a']

def test_multiple_documents():
    assert ids([hit(),hit('b','y')])==['a','b']

def test_quota_override():
    assert ids([hit(),hit('b')],per_document=2)==['a','b']

def test_threshold():
    assert ids([hit()],threshold=.9)==[]

def test_limit():
    assert ids([hit(),hit('b','y')],limit=1)==['a']

def test_tie_order():
    assert ids([hit('b','y'),hit('a')])==['a','b']

def test_duplicates():
    with pytest.raises(ValueError): ids([hit(),hit()])

def test_invalid_score():
    with pytest.raises(ValueError): ids([hit(score=float('nan'))])

def test_inventory_limit():
    with pytest.raises(ValueError): ids([hit(),hit('b','y')],limit=1,maximum=1)
