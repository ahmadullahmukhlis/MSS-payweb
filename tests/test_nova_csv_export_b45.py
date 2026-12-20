import pytest
import csv,io
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.nova_resources import AdminResources,Resource
from pyweb.nova_csv_export import export_page,_cell
class Row(Model):
    __tablename__='nova_export_b45'
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    title:Mapped[str]
@pytest.fixture
def service():
    d=Database('sqlite://');Row.__table__.create(d.engine)
    with d.transaction() as s:s.add_all([Row(id=1,owner=1,title='é'),Row(id=2,owner=1,title='=1'),Row(id=3,owner=2,title='private')])
    yield AdminResources(d,{'rows':Resource(Row,('title',),lambda u:Row.owner==u,lambda u,a:u==1)})
    d.engine.dispose()

def test_scope(service):
    assert 'private' not in export_page(service,1,'rows')['content'].decode()

def test_cursor(service):
    assert export_page(service,1,'rows',limit=1)['next_after']==1

def test_byte_budget(service):
    with pytest.raises(ValueError):export_page(service,1,'rows',max_bytes=1)

def test_exact_budget(service):
    r=export_page(service,1,'rows');assert export_page(service,1,'rows',max_bytes=len(r['content']))==r

def test_denied(service):
    with pytest.raises(PermissionError):export_page(service,2,'rows')

def test_formula(service):
    assert _cell('=1')=="'=1"

def test_invisible_prefix(service):
    assert _cell(chr(0xfeff)+'=1').startswith("'")

def test_negative_number(service):
    assert _cell(-3)=='-3'

def test_nonfinite(service):
    with pytest.raises(ValueError):_cell(float('nan'))

def test_null_byte(service):
    with pytest.raises(ValueError):_cell('a'+chr(0))
