import pytest
from sqlalchemy import String
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.database_transactional_chunk_insert import *
class InsertPolicyTest(Model):
    __tablename__="insert_policy_test_dec21w"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(40))
def policy():return insertion_policy(InsertPolicyTest,allowed=["id","name"],required=["id"],unique=["id"])
def rows():return [{"id":1,"name":" a "}]
@pytest.fixture
def db():
    d=Database("sqlite://");InsertPolicyTest.__table__.create(d.engine)
    try:yield d
    finally:d.dispose()
def test_policy():
    with pytest.raises(ValueError):insertion_policy(InsertPolicyTest,allowed=["unknown"])
def test_validate():
    with pytest.raises(ValueError):insertion_validate(InsertPolicyTest,rows()+rows(),policy())
def test_transform():assert insertion_transform(InsertPolicyTest,rows(),policy(),{"name":str.strip})[0]["name"]=="a"
def test_defaults():assert insertion_defaults(InsertPolicyTest,[{"id":1}],policy(),{"name":"a"})[0]["name"]=="a"
def test_callbacks():
    with pytest.raises(ValueError):insertion_validate_callbacks(InsertPolicyTest,rows(),policy(),{"id":lambda _:False})
def test_authorize():
    with pytest.raises(PermissionError):insertion_authorize(InsertPolicyTest,rows(),policy(),None,lambda *_:True)
def test_execute(db):
    with db.transaction() as s:assert len(insertion_execute(s,InsertPolicyTest,rows(),policy()))==1
def test_transaction(db):assert insertion_transaction(db,InsertPolicyTest,rows(),policy())==1
def test_chunks(db):
    with db.transaction() as s:assert len(insertion_chunks(s,InsertPolicyTest,rows(),policy(),chunk_size=1))==1
def test_plan():assert insertion_plan_report(InsertPolicyTest,rows(),policy())["rows"]==1
