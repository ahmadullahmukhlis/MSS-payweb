import json
from io import StringIO
import pytest
from sqlalchemy import create_engine, MetaData, Table, Column, Integer, String, ForeignKey
from pyweb.cli_schema_inspection import database_schema, show_schema

@pytest.fixture
def engine():
    engine=create_engine("sqlite://")
    metadata=MetaData()
    Table("categories",metadata,Column("id",Integer,primary_key=True))
    products=Table("products",metadata,Column("id",Integer,primary_key=True),Column("category_id",ForeignKey("categories.id")),Column("name",String(100),index=True,nullable=False))
    metadata.create_all(engine)
    with engine.begin() as conn:
        conn.execute(products.insert().values(id=1,name="private-record"))
    yield engine
    engine.dispose()

def test_list(engine):
    assert database_schema(engine)["tables"]==["categories","products"]

def test_details(engine):
    data=database_schema(engine,table="products")
    assert data["primary_key"]==["id"]
    assert data["foreign_keys"][0]["target_table"]=="categories"
    assert data["indexes"][0]["columns"]==["name"]
    assert not next(c for c in data["columns"] if c["name"]=="name")["nullable"]

def test_output(engine):
    out=StringIO()
    assert show_schema(engine,table="products",as_json=True,stream=out)==0
    assert json.loads(out.getvalue())["table"]=="products"
    assert "private-record" not in out.getvalue()

def test_missing(engine):
    with pytest.raises(ValueError,match="Table not found"):
        database_schema(engine,table="missing")

def test_table_display(engine):
    out=StringIO()
    show_schema(engine,table="products",stream=out,color_mode=False)
    assert "Foreign keys" in out.getvalue()
    assert "Indexes" in out.getvalue()
