from pyweb.database_index_column_order_audit import *
from types import SimpleNamespace
import pytest
from sqlalchemy import create_engine,text
@pytest.fixture
def db():
    engine=create_engine("sqlite://")
    with engine.begin() as c:
        c.execute(text("CREATE TABLE t (a INTEGER,b INTEGER,c INTEGER)"))
        c.execute(text("CREATE INDEX ix_t_ab ON t(a,b)"))
        c.execute(text("CREATE UNIQUE INDEX ix_t_c ON t(c)"))
    yield SimpleNamespace(engine=engine)
    engine.dispose()

def test_index_inventory(db):
    assert len(index_inventory(db,"t"))==2

def test_index_prefix_covered(db):
    assert index_prefix_covered(db,"t",["a"])

def test_index_missing_prefixes(db):
    assert index_missing_prefixes(db,"t",[["a"],["b"]])==(("b",),)

def test_index_redundant_prefixes(db):
    assert index_redundant_prefixes(db,"t")==()

def test_index_columns_by_name(db):
    assert index_columns_by_name(db,"t","ix_t_ab")==("a","b")

def test_index_unique_names(db):
    assert index_unique_names(db,"t")==("ix_t_c",)

def test_index_coverage_report(db):
    assert index_coverage_report(db,"t",[["a"],["b"]])["covered"]==1

def test_index_require_prefixes(db):
    assert index_require_prefixes(db,"t",[["a"]])["covered"]==1

def test_index_inventory_diff(db):
    assert index_inventory_diff([],index_inventory(db,"t"))["added"]==("ix_t_ab","ix_t_c")

def test_index_schema_inventory(db):
    assert set(index_schema_inventory(db))=={"t"}
