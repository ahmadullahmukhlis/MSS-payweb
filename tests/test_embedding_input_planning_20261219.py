import pytest
from pyweb import ai_embedding_input_byte_limit as m
from types import SimpleNamespace
def provider():
    return SimpleNamespace(embed=lambda s:[len(s)])

def test_validate_byte_budget():
    with pytest.raises(ValueError):m.validate_byte_budget(True)

def test_input_bytes():
    assert m.input_bytes("سلام")==8

def test_require_input():
    with pytest.raises(ValueError):m.require_input("سلام",max_bytes=7)

def test_remaining_budget():
    assert m.remaining_budget("abc",max_bytes=4)==1

def test_split_input():
    assert m.split_input("aéa",max_bytes=2)==("a","é","a")

def test_prepare_batch():
    with pytest.raises(ValueError):m.prepare_batch(["ab","cd"],max_total=3)

def test_batch_report():
    assert m.batch_report(["é","x"])["bytes"]==3

def test_embed_checked():
    assert m.embed_checked(provider(),"abc")==[3]

def test_embed_batch():
    assert m.embed_batch(provider(),["a","bb"])==([1],[2])

def test_embed_authorized():
    with pytest.raises(PermissionError):m.embed_authorized(provider(),["a"],actor=1,authorize=lambda *a:False)
