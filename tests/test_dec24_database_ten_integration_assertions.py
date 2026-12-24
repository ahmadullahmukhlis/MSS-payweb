import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.testing_database_assertions import DatabaseAssertions

class Parent(Model):
    __tablename__="dec24_assert_parent"
    id:Mapped[int]=mapped_column(primary_key=True)

class Item(Model):
    __tablename__="dec24_assert_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    category:Mapped[str]
    amount:Mapped[int]
    previous:Mapped[int|None]
    parent_id:Mapped[int|None]
    deleted_at:Mapped[str|None]

@pytest.fixture
def assertions():
    db=Database("sqlite://")
    Parent.__table__.create(db.engine)
    Item.__table__.create(db.engine)
    with db.transaction() as s:
        s.add(Parent(id=1))
        s.add_all([
            Item(id=1,category="a",amount=10,previous=10,parent_id=1),
            Item(id=2,category="a",amount=20,previous=None,parent_id=None),
            Item(id=3,category="b",amount=30,previous=20,parent_id=9,deleted_at="2026-01-01")])
        s.flush()
        yield DatabaseAssertions(s,Item)
    db.engine.dispose()

def test_numeric_and_membership_assertions(assertions):
    a=assertions
    assert a.assert_sum_between("amount",29,31,{"category":"a"}) is a
    a.assert_any_null("previous").assert_count_where_in("amount",[10,20],2)
    a.assert_all_in("amount",[10,20,30])
    for operation in (lambda:a.assert_sum_between("amount",0,1),
                      lambda:a.assert_any_null("amount"),
                      lambda:a.assert_count_where_in("amount",[10],2),
                      lambda:a.assert_all_in("previous",[10,20])):
        with pytest.raises(AssertionError):operation()

def test_group_aggregates(assertions):
    a=assertions
    a.assert_group_sums("category","amount",{"a":30,"b":30})
    a.assert_group_distinct_counts("category","previous",{"a":1,"b":1})
    with pytest.raises(AssertionError):a.assert_group_sums("category","amount",{"a":30})
    with pytest.raises(AssertionError):a.assert_group_distinct_counts("category","previous",{"a":2,"b":1})

def test_null_safe_column_comparison(assertions):
    a=assertions
    a.assert_columns_equal("amount","previous",{"id":1})
    a.assert_columns_different("amount","previous",{"id":2})
    with pytest.raises(AssertionError):a.assert_columns_equal("amount","previous")
    with pytest.raises(AssertionError):a.assert_columns_different("amount","previous",{"id":1})

def test_relationship_and_lifecycle(assertions):
    a=assertions
    a.assert_no_orphans("parent_id",Parent,"id",{"category":"a"})
    with pytest.raises(AssertionError):a.assert_no_orphans("parent_id",Parent,"id")
    with pytest.raises(AssertionError):a.assert_no_orphans("parent_id",Parent,"id",{"category":"a"},allow_null=False)
    a.assert_active_count(2)
    with pytest.raises(AssertionError):a.assert_active_count(3)
    with pytest.raises(ValueError):a.assert_active_count(2,{"deleted_at":None})
