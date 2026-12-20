import pytest
from itertools import repeat
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.exc import InvalidRequestError
from pyweb.database import Database,Model
from pyweb.database_query_required_columns import selected_columns
class B54Selected(Model):
    __tablename__='b54_selected'
    id:Mapped[int]=mapped_column(primary_key=True)
    detail:Mapped[str]
@pytest.fixture
def q():
    db=Database('sqlite://');B54Selected.__table__.create(db.engine)
    with db.transaction() as s:B54Selected.create(s,id=1,detail='data')
    with db.transaction() as s:yield B54Selected.query(s)
    db.engine.dispose()

def test_selected(q):
    assert selected_columns(q,['id']).first().id==1

def test_raises(q):
    row=selected_columns(q,['id']).first()
    with pytest.raises(InvalidRequestError):_ = row.detail

def test_deferred(q):
    assert selected_columns(q,['id'],raiseload=False).first().detail=='data'

def test_full(q):
    assert selected_columns(q,['id','detail']).first().detail=='data'

def test_generator(q):
    assert selected_columns(q,(x for x in ['id'])).first().id==1

def test_duplicate(q):
    with pytest.raises(ValueError):selected_columns(q,['id','id'])

def test_unknown(q):
    with pytest.raises(ValueError):selected_columns(q,['missing'])

def test_scalar(q):
    with pytest.raises(ValueError):selected_columns(q,'id')

def test_infinite(q):
    with pytest.raises(ValueError):selected_columns(q,repeat('id'))

def test_invalid_mode(q):
    with pytest.raises(ValueError):selected_columns(q,['id'],raiseload=1)
