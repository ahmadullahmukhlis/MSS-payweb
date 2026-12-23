from pyweb.service_schema_installation import *
from sqlalchemy import create_engine,Integer,String
from sqlalchemy.orm import Mapped,mapped_column
from types import SimpleNamespace
import pytest
class Dec23Service(Model):
    __tablename__="dec23_service_schema"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    value:Mapped[str]=mapped_column(String)
@pytest.fixture
def db():
    e=create_engine("sqlite://")
    yield SimpleNamespace(engine=e)
    e.dispose()

def test_service_model_tables(db):
    assert service_model_tables([Dec23Service])==(Dec23Service.__table__,)

def test_service_table_names(db):
    assert service_table_names([Dec23Service])==("dec23_service_schema",)

def test_service_table_dependencies(db):
    assert service_table_dependencies([Dec23Service])=={"dec23_service_schema":()}

def test_service_missing_dependencies(db):
    assert service_missing_dependencies(db,[Dec23Service])==()

def test_service_install_plan(db):
    assert service_install_plan(db,[Dec23Service])["missing"]==("dec23_service_schema",)

def test_service_require_dependencies(db):
    assert service_require_dependencies(db,[Dec23Service])==("dec23_service_schema",)

def test_service_install_checked(db):
    assert service_install_checked(db,[Dec23Service])["missing"]==()

def test_service_schema_columns(db):
    assert service_schema_columns([Dec23Service])=={"dec23_service_schema":("id","value")}

def test_service_schema_missing_columns(db):
    assert service_schema_missing_columns(db,[Dec23Service])=={"dec23_service_schema":("id","value")}

def test_service_schema_ready(db):
    assert not service_schema_ready(db,[Dec23Service])
