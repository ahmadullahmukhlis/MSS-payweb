import pytest
from pyweb.ai_embedding_inventory_digest import embedding_digest
def row(id='a',text='hello',vector=None): return dict(id=id,text=text,vector=[1,2] if vector is None else vector)
def run(rows,**kw):
    opts=dict(dimension=2);opts.update(kw)
    return embedding_digest(rows,**opts)

def test_deterministic():
    assert run([row()])==run([row()])

def test_order_independent():
    assert run([row(),row('b')])==run([row('b'),row()])

def test_text_changes_digest():
    assert run([row()])!=run([row(text='other')])

def test_vector_changes_digest():
    assert run([row()])!=run([row(vector=[2,1])])

def test_id_changes_digest():
    assert run([row()])!=run([row('b')])

def test_count():
    assert run([row(),row('b')])['count']==2

def test_duplicate():
    with pytest.raises(ValueError): run([row(),row()])

def test_dimension():
    with pytest.raises(ValueError): run([row(vector=[1])])

def test_nonfinite():
    with pytest.raises(ValueError): run([row(vector=[1,float('inf')])])

def test_byte_budget():
    with pytest.raises(ValueError): run([row()],max_bytes=1)
