import pytest
from pyweb import ai_embedding_model_collection_contract as m
def contract():return m.EmbeddingContract("local","model",3)

def test_as_dict():
    assert contract().as_dict()["dimensions"]==3

def test_from_dict():
    assert m.EmbeddingContract.from_dict(contract().as_dict())==contract()

def test_fingerprint():
    assert len(contract().fingerprint())==64

def test_compatible():
    assert not contract().compatible(m.EmbeddingContract("local","model",4))

def test_with_revision():
    assert contract().with_revision("2").collection("x")!=contract().collection("x")

def test_with_dimensions():
    assert contract().with_dimensions(4).dimensions==4

def test_validate_vector():
    with pytest.raises(ValueError):
        contract().validate_vector([1,2])

def test_validate_vectors():
    assert contract().validate_vectors([[1,2,3]])==((1.,2.,3.),)

def test_require_compatible():
    with pytest.raises(ValueError):
        contract().require_compatible(contract().with_revision("2"))

def test_collection_report():
    assert contract().collection_report("x")["collection"]==contract().collection("x")
