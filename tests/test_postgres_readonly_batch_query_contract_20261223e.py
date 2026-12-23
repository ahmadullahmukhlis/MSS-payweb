import pytest
from sqlalchemy import select,literal
from unittest.mock import Mock
from pyweb import database_transaction_readonly as m
@pytest.fixture
def statement():return select(literal(1).label('value'))

def test_readonly_row_budget(statement):
    with pytest.raises(ValueError):m.readonly_row_budget(True)

def test_readonly_bound_statement(statement):
    assert m.readonly_bound_statement(statement.limit(1),10)._limit_clause.value==1

def test_readonly_query_plan(statement):
    assert m.readonly_query_plan({'one':{'statement':statement}})['one']['limit']==1000

def test_readonly_execute_rows(statement):
    s=Mock();s.get_bind.return_value.dialect.name='postgresql';s.in_transaction.return_value=True;s.execute.return_value.scalar_one.return_value='on';s.execute.return_value.mappings.return_value.all.return_value=[{'value':1}];assert m.readonly_execute_rows(s,statement)==[{'value':1}]

def test_readonly_batch(statement):
    with pytest.raises(ValueError):m.readonly_batch(None,{'one':{'statement':statement}},max_total_rows=0)

def test_readonly_batch_report(statement):
    assert m.readonly_batch_report({'one':[{'x':1}]})['rows']==1

def test_readonly_scalar_row(statement):
    assert m.readonly_scalar_row([{'x':1}])==1

def test_readonly_batch_scalars(statement):
    with pytest.raises(ValueError):m.readonly_batch_scalars(None,{})

def test_readonly_batch_require_counts(statement):
    with pytest.raises(RuntimeError):m.readonly_batch_require_counts({'one':[]},{'one':1})

def test_readonly_batch_map(statement):
    with pytest.raises(TypeError):m.readonly_batch_map(None,{},None)
