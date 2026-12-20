import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.testing_transaction_boundaries import isolated_session,assert_no_changes
class Batch53BoundaryRow(Model):
    __tablename__='test_b53_boundary_rows'
    id:Mapped[int]=mapped_column(primary_key=True)
@pytest.fixture
def db():
    d=Database('sqlite://');Batch53BoundaryRow.__table__.create(d.engine);yield d;d.engine.dispose()
def exists(db,i):
    with db.transaction() as s:return s.get(Batch53BoundaryRow,i) is not None
def insert(db,i):
    with db.transaction() as s:s.add(Batch53BoundaryRow(id=i))

def test_flush(db):
    with isolated_session(db) as s:s.add(Batch53BoundaryRow(id=1));s.flush()
    assert not exists(db,1)

def test_commit(db):
    with isolated_session(db) as s:s.add(Batch53BoundaryRow(id=1));s.commit()
    assert not exists(db,1)

def test_multiple_commits(db):
    with isolated_session(db) as s:
        s.add(Batch53BoundaryRow(id=1));s.commit();s.add(Batch53BoundaryRow(id=2));s.commit()
    assert not exists(db,1) and not exists(db,2)

def test_preserve(db):
    insert(db,1)
    with isolated_session(db) as s:s.delete(s.get(Batch53BoundaryRow,1));s.commit()
    assert exists(db,1)

def test_exception(db):
    with pytest.raises(RuntimeError):
        with isolated_session(db) as s:s.add(Batch53BoundaryRow(id=1));s.commit();raise RuntimeError()
    assert not exists(db,1)

def test_count_unchanged(db):
    assert_no_changes(db,Batch53BoundaryRow,lambda:None)

def test_count_changed(db):
    with pytest.raises(AssertionError):assert_no_changes(db,Batch53BoundaryRow,lambda:insert(db,1))

def test_operation_error(db):
    def fail():raise RuntimeError('operation')
    with pytest.raises(RuntimeError):assert_no_changes(db,Batch53BoundaryRow,fail,check_on_error=True)

def test_change_then_error(db):
    def fail():insert(db,1);raise RuntimeError('operation')
    with pytest.raises(AssertionError):assert_no_changes(db,Batch53BoundaryRow,fail,check_on_error=True)

def test_invalid_policy(db):
    with pytest.raises(ValueError):assert_no_changes(db,Batch53BoundaryRow,lambda:None,check_on_error=1)
