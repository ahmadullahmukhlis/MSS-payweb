from pyweb.database_model_constraint_naming_audit import *
from sqlalchemy import Table,Column,Integer,String,UniqueConstraint,CheckConstraint
def metadata():
    m=MetaData();Table("items",m,Column("id",Integer,primary_key=True),Column("code",String),UniqueConstraint("code",name="uq_items_code"),CheckConstraint("id > 0",name="ck_items_id"));return m

def test_constraint_inventory():
    assert len(constraint_inventory(metadata()))==2

def test_constraint_names():
    assert set(constraint_names(metadata()))=={"uq_items_code","ck_items_id"}

def test_constraint_name_violations():
    assert constraint_name_violations(metadata(),r"(uq|ck)_.*")==()

def test_constraint_kind_counts():
    assert constraint_kind_counts(metadata())=={"CheckConstraint":1,"UniqueConstraint":1}

def test_constraint_table_counts():
    assert constraint_table_counts(metadata())=={"items":2}

def test_constraint_prefix_violations():
    assert constraint_prefix_violations(metadata(),{"UniqueConstraint":"uq_"})==()

def test_constraint_inventory_diff():
    assert len(constraint_inventory_diff([],constraint_inventory(metadata()))["added"])==2

def test_constraint_require_named():
    assert len(constraint_require_named(metadata()))==2

def test_constraint_naming_report():
    assert constraint_naming_report(metadata())["ready"]

def test_constraint_require_policy():
    assert constraint_require_policy(metadata(),prefixes={"UniqueConstraint":"uq_"})["ready"]
