import pytest
from sqlalchemy import Column,Integer,JSON
from sqlalchemy.orm import declarative_base
from unittest.mock import Mock
from pyweb.query_json import *
Base=declarative_base()
class Row(Base):
    __tablename__='rows_json_ops'
    id=Column(Integer,primary_key=True)
    payload=Column(JSON)
@pytest.fixture
def q():
    q=Mock();q.model=Row
    return q

def test_json_integer_gte(q):
    json_integer_gte(q,'payload',['age'],3)
    assert '>=' in str(q.filter.call_args.args[0])

def test_json_integer_lte(q):
    json_integer_lte(q,'payload',['age'],3)
    assert '<=' in str(q.filter.call_args.args[0])

def test_json_number_gt(q):
    with pytest.raises(ValueError):json_number_gt(q,'payload',['n'],float('nan'))

def test_json_number_lt(q):
    json_number_lt(q,'payload',['n'],3.5)
    assert '<' in str(q.filter.call_args.args[0])

def test_json_string_not_equal(q):
    json_string_not_equal(q,'payload',['name'],'a')
    assert '!=' in str(q.filter.call_args.args[0])

def test_json_integer_not_in(q):
    with pytest.raises(ValueError):json_integer_not_in(q,'payload',['n'],[True])

def test_json_boolean_not_equal(q):
    with pytest.raises(TypeError):json_boolean_not_equal(q,'payload',['enabled'],1)

def test_json_string_null(q):
    json_string_null(q,'payload',['name'])
    assert 'IS NULL' in str(q.filter.call_args.args[0])

def test_json_string_not_null(q):
    json_string_not_null(q,'payload',['name'])
    assert 'IS NOT NULL' in str(q.filter.call_args.args[0])

def test_json_typed_expression(q):
    from sqlalchemy import Integer
    assert isinstance(json_typed_expression(q,'payload',['n'],'integer').type,Integer)
