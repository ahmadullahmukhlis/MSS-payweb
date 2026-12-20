import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Database,SoftDeletes
from pyweb.orm_query_grouped_aggregate import grouped_count
class Item(Model,SoftDeletes):
    __tablename__='grouped_scope_b42'
    __hidden__=('secret',)
    id:Mapped[int]=mapped_column(primary_key=True)
    kind:Mapped[str|None]=mapped_column('kind_db',nullable=True)
    secret:Mapped[str]
@pytest.fixture
def query():
    db=Database('sqlite://');Item.__table__.create(db.engine)
    with db.transaction() as s:
        for i,k in enumerate(['a','a','b',None,'c'],1): Item.create(s,id=i,kind=k,secret='x')
        Item.find(s,5).delete(s)
        yield Item.query(s)
    db.engine.dispose()
def counts(q,**kw): return {r['value']:r['count'] for r in grouped_count(q,'kind',**kw)}

def test_mapped_alias(query):
    assert counts(query)['a']==2

def test_null_group(query):
    assert counts(query)[None]==1

def test_soft_delete(query):
    assert 'c' not in counts(query)

def test_include_deleted(query):
    assert counts(query.with_trashed())['c']==1

def test_ordered_limit(query):
    assert counts(query.order_by('id',descending=True).limit(2))=={None:1,'b':1}

def test_offset_scope(query):
    assert counts(query.order_by('id').offset(2).limit(1))=={'b':1}

def test_zero_limit(query):
    assert counts(query.limit(0))=={}

def test_filtered(query):
    assert counts(query.where('kind','a'))=={'a':2}

def test_group_budget(query):
    with pytest.raises(ValueError): counts(query,max_groups=1)

def test_hidden_field(query):
    with pytest.raises(ValueError): grouped_count(query,'secret')
