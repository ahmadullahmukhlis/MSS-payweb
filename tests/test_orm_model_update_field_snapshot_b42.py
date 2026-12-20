import pytest
from sqlalchemy import JSON
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Database
from pyweb.orm_model_update_field_snapshot import field_changes
class Item(Model):
    __tablename__='snapshot_b42'
    __hidden__=('private',)
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    private:Mapped[str]
    data:Mapped[dict]=mapped_column(JSON)
@pytest.fixture
def row():
    db=Database('sqlite://');Item.__table__.create(db.engine)
    with db.transaction() as s:
        yield Item.create(s,name='old',private='x',data={'a':[1]})
    db.engine.dispose()

def test_unchanged(row):
    assert field_changes(row,allowed=['name'])=={}

def test_previous(row):
    row.name='new'
    assert field_changes(row,allowed=['name'])['name']['previous']=='old'

def test_current(row):
    row.name='new'
    assert field_changes(row,allowed=['name'])['name']['current']=='new'

def test_known_previous(row):
    row.name='new'
    assert field_changes(row,allowed=['name'])['name']['previous_known']

def test_copy_current(row):
    row.data={'a':[2]};r=field_changes(row,allowed=['data']);r['data']['current']['a'].append(3)
    assert row.data=={'a':[2]}

def test_copy_previous(row):
    row.data={'a':[2]};r=field_changes(row,allowed=['data']);r['data']['previous']['a'].append(3)
    assert field_changes(row,allowed=['data'])['data']['previous']=={'a':[1]}

def test_hidden(row):
    with pytest.raises(ValueError): field_changes(row,allowed=['private'])

def test_scalar_rejected(row):
    with pytest.raises(ValueError): field_changes(row,allowed='name')

def test_duplicate(row):
    with pytest.raises(ValueError): field_changes(row,allowed=['name','name'])

def test_unknown(row):
    with pytest.raises(ValueError): field_changes(row,allowed=['unknown'])
