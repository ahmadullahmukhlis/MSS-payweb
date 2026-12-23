import pytest
from sqlalchemy import create_engine,text
from pyweb import monitoring_sql_statement_count_scope as m

def test_statement_budget():
    with pytest.raises(ValueError):m.statement_budget(True)

def test_statement_count():
    assert m.statement_count({'statements':3})==3

def test_statement_budget_report():
    assert not m.statement_budget_report({'statements':3},2)['within_budget']

def test_require_statement_budget():
    with pytest.raises(RuntimeError):m.require_statement_budget({'statements':2},1)

def test_nested_statement_scope():
    engine=create_engine('sqlite://');counter=m.StatementCounter(engine)
    try:
        with counter.scope() as outer:
            with m.nested_statement_scope(counter) as inner:
                with engine.connect() as c:c.execute(text('select 1'))
        assert outer['statements']==inner['statements']==1
    finally:counter.close();engine.dispose()

def test_budgeted_statement_scope():
    engine=create_engine('sqlite://');counter=m.StatementCounter(engine)
    try:
        with pytest.raises(RuntimeError):
            with m.budgeted_statement_scope(counter,0):
                with engine.connect() as c:c.execute(text('select 1'))
    finally:counter.close();engine.dispose()

def test_measure_statements():
    engine=create_engine('sqlite://');counter=m.StatementCounter(engine)
    try:assert m.measure_statements(counter,lambda:7)=={'value':7,'statements':0}
    finally:counter.close();engine.dispose()

def test_run_statement_budget():
    engine=create_engine('sqlite://');counter=m.StatementCounter(engine)
    try:assert m.run_statement_budget(counter,0,lambda:7)==7
    finally:counter.close();engine.dispose()

def test_transaction_statement_budget():
    with pytest.raises(TypeError):m.transaction_statement_budget(None,None,0,None)

def test_statement_budget_dependency():
    assert callable(m.statement_budget_dependency(None,1))
