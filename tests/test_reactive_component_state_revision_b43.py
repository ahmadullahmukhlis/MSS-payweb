import pytest
from types import SimpleNamespace
from fastapi import HTTPException
from pyweb.reactive_component_state_revision import require_revision,revisioned_action
def status(fn):
    with pytest.raises(HTTPException) as e: fn()
    return e.value.status_code

def test_zero():
    assert require_revision(0,0)==1

def test_increment():
    assert require_revision(7,7)==8

def test_conflict():
    assert status(lambda:require_revision(0,1))==409

def test_boolean():
    assert status(lambda:require_revision(True,1))==422

def test_negative():
    assert status(lambda:require_revision(-1,-1))==422

def test_overflow():
    assert status(lambda:require_revision(2**63-1,2**63-1))==422

def test_invalid_callbacks():
    with pytest.raises(TypeError): revisioned_action(None,lambda *a:True)

def test_missing_revision():
    assert status(lambda:revisioned_action(lambda *a:pytest.fail('load'),lambda *a:True)(1,object()))==422

def test_cas_failure():
    assert status(lambda:revisioned_action(lambda *a:0,lambda *a:False)(1,SimpleNamespace(revision=0)))==409

def test_cas_arguments():
    calls=[];d=SimpleNamespace(revision=3);revisioned_action(lambda *a:3,lambda *a:(calls.append(a) or True))(1,d)
    assert calls==[(1,d,3,4)]
