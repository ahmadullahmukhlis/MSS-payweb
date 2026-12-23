import pytest
from sqlalchemy import Integer, String, create_engine
from sqlalchemy.orm import Mapped, mapped_column, Session
from pyweb.database import Model
from pyweb import orm_keyset_batches as m
class KeysetExample20261223(Model):
    __tablename__='keyset_example_20261223'
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    name:Mapped[str]=mapped_column(String(50))
@pytest.fixture
def s():
    engine=create_engine('sqlite://')
    KeysetExample20261223.__table__.create(engine)
    with Session(engine) as session:
        session.add_all([KeysetExample20261223(id=i,name=str(i)) for i in range(1,6)])
        session.commit()
        yield session
    engine.dispose()
M=KeysetExample20261223

def test_keyset_policy(s):
    assert m.keyset_policy(size=2)['size']==2

def test_keyset_attribute(s):
    assert m.keyset_attribute(M)=='id'

def test_keyset_identity(s):
    assert m.keyset_identity(M,s.get(M,1))==1

def test_keyset_page(s):
    assert m.keyset_page(M,s,size=2)['next_after']==2

def test_keyset_pages(s):
    assert [p['next_after'] for p in m.keyset_pages(M,s,size=2)]==[2,4,5]

def test_keyset_checkpoint(s):
    assert m.keyset_checkpoint(M,m.keyset_page(M,s,size=2))['after']==2

def test_keyset_resume(s):
    p=m.keyset_page(M,s,size=2);assert m.keyset_resume(M,s,m.keyset_checkpoint(M,p),size=2)['next_after']==4

def test_keyset_collect(s):
    assert len(m.keyset_collect(M,s,size=2)['rows'])==5

def test_keyset_process(s):
    seen=[];assert m.keyset_process(M,s,lambda row:seen.append(row.id),size=2)['processed']==5 and seen==[1,2,3,4,5]

def test_keyset_require_exhausted(s):
    with pytest.raises(RuntimeError):m.keyset_require_exhausted(m.keyset_collect(M,s,size=2,max_batches=1))
