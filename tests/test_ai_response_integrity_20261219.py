import pytest
from pyweb import ai_provider_response_contract as m
from types import SimpleNamespace
def provider():return SimpleNamespace(embed=lambda t:[3,4],complete=lambda messages:"hello")

def test_validate_dimensions():
    with pytest.raises(ValueError):m.validate_dimensions(True)

def test_validate_vector():
    with pytest.raises(ValueError):m.validate_vector([0,0],2)

def test_vector_norm():
    assert m.vector_norm([3,4],2)==5

def test_normalized_vector():
    assert m.normalized_vector([3,4],2)==[.6,.8]

def test_validate_completion():
    with pytest.raises(ValueError):m.validate_completion(" ")

def test_completion_report():
    assert m.completion_report("é")["bytes"]==2

def test_embedding_report():
    assert m.embedding_report([3,4],2)["norm"]==5

def test_StrictResponseProvider():
    p=m.StrictResponseProvider(provider(),dimensions=2,normalize=True);assert p.embed("a")==[.6,.8] and p.complete([])=="hello"

def test_validate_vector_batch():
    assert m.validate_vector_batch([[3,4]],2)==([3,4],)

def test_vector_batch_report():
    assert m.vector_batch_report([[3,4]],2)["max_norm"]==5
