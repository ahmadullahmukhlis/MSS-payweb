import pytest
from pyweb import database_query_budget as m
from sqlalchemy import create_engine
@pytest.fixture
def connection():
    engine=create_engine("sqlite://")
    with engine.connect() as conn:yield conn
    engine.dispose()

def test_validate_budget():
    with pytest.raises(ValueError):
        m.validate_budget(True)

def test_remaining_queries():
    assert m.remaining_queries({"count":2},5)==3

def test_budget_report():
    assert m.budget_report({"count":4},3)["exceeded"]

def test_assert_query_count():
    assert m.assert_query_count({"count":2},2)

def test_observe_queries(connection):
    with m.observe_queries(connection) as stats:connection.exec_driver_sql("SELECT 1")
    assert stats=={"count":1,"executemany":0}

def test_statement_category():
    assert m.statement_category(" select 1")=="SELECT"

def test_observe_categories(connection):
    with m.observe_categories(connection) as stats:connection.exec_driver_sql("SELECT 1")
    assert stats["categories"]=={"SELECT":1}

def test_query_delta():
    assert m.query_delta(2,5)==3

def test_run_with_budget(connection):
    result,report=m.run_with_budget(connection,1,lambda:connection.exec_driver_sql("SELECT 1").scalar());assert result==1 and report["count"]==1

def test_assert_no_queries(connection):
    with pytest.raises(RuntimeError):
        with m.assert_no_queries(connection):connection.exec_driver_sql("SELECT 1")
