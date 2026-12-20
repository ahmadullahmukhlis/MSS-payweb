import pytest
from pyweb.ai_embedding_inventory_digest import embedding_digest,verify_embedding_digest
A={"id":"a","text":"private","vector":[1,2]}
B={"id":"b","text":"another","vector":[3,4]}
def manifest(rows): return embedding_digest(rows,dimension=2)
def verify(rows,expected,**kw): return verify_embedding_digest(rows,expected,dimension=2,**kw)
def test_exact(): assert verify([A,B],manifest([A,B]))==manifest([A,B])
def test_order_independent(): assert verify([B,A],manifest([A,B]))==manifest([A,B])
def test_empty(): assert verify([],manifest([]))["count"]==0
def test_changed_text():
    with pytest.raises(ValueError): verify([{**A,"text":"new"}],manifest([A]))
def test_changed_vector():
    with pytest.raises(ValueError): verify([{**A,"vector":[2,1]}],manifest([A]))
def test_missing_record():
    with pytest.raises(ValueError): verify([A],manifest([A,B]))
def test_invalid_digest():
    with pytest.raises(ValueError): verify([A],{**manifest([A]),"sha256":"bad"})
def test_boolean_count():
    with pytest.raises(ValueError): verify([A],{**manifest([A]),"count":True})
def test_dimension():
    with pytest.raises(ValueError): verify([A],{**manifest([A]),"dimension":3})
def test_budget():
    with pytest.raises(ValueError): verify([A,B],manifest([A,B]),maximum=1)
