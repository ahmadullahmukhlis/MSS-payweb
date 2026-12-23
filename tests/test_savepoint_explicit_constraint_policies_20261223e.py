import pytest
from types import SimpleNamespace
from unittest.mock import Mock
from sqlalchemy.exc import IntegrityError
from pyweb import database_savepoint_constraint_recovery as m
@pytest.fixture
def error():return IntegrityError('statement',{},SimpleNamespace(sqlstate='23505'))

def test_integrity_kind(error):
    assert m.integrity_kind(error)=='unique'

def test_recovery_policy(error):
    with pytest.raises(ValueError):m.recovery_policy(['unknown'])

def test_recover_only(error):
    assert m.recover_only(['unique'])(error)

def test_attempt_with_policy(error):
    with pytest.raises(ValueError):m.attempt_with_policy(None,lambda s:1,kinds=['unknown'])

def test_named_insert_operations(error):
    assert m.named_insert_operations({'a':print})==(('a',print),)

def test_attempt_named_inserts(error):
    with pytest.raises(ValueError):m.attempt_named_inserts(None,{},kinds=['unique'])

def test_named_insert_summary(error):
    assert m.named_insert_summary({'a':{'inserted':True},'b':{'inserted':False}})['rejected']==('b',)

def test_require_all_inserts(error):
    with pytest.raises(RuntimeError):m.require_all_inserts({'a':{'inserted':False}})

def test_attempt_insert_transaction(error):
    with pytest.raises(ValueError):m.attempt_insert_transaction(None,{},require_all=True)

def test_insert_rejected_operations(error):
    assert m.insert_rejected_operations({'a':print},{'a':{'inserted':False}})=={'a':print}
