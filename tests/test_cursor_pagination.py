import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb import Database,Model,SoftDeletes
from pyweb.cursor_pagination import CursorPaginator


class CursorProduct(SoftDeletes,Model):
    __tablename__='test_cursor_products'
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    name:Mapped[str]


class CursorNaturalKey(Model):
    __tablename__='test_cursor_natural'
    key:Mapped[str]=mapped_column(primary_key=True)


@pytest.fixture
def db(tmp_path):
    db=Database('sqlite:///'+str(tmp_path/'cursor.sqlite'))
    CursorProduct.__table__.create(db.engine)
    with db.transaction() as s:
        for i in range(1,9):
            CursorProduct.create(s,id=i,owner=7 if i!=3 else 8,name=str(i))
        CursorProduct.find(s,5).delete(s)
    yield db
    db.engine.dispose()


def ids(page):return [row.id for row in page['data']]


def test_forward_and_scope_filters(db):
    pager=CursorPaginator(b'a'*32)
    with db.transaction() as s:
        opts={'scope':'owner:7','per_page':2}
        first=pager.page(CursorProduct,s,CursorProduct.owner==7,**opts)
        second=pager.page(CursorProduct,s,CursorProduct.owner==7,cursor=first['next_cursor'],**opts)
        third=pager.page(CursorProduct,s,CursorProduct.owner==7,cursor=second['next_cursor'],**opts)
        assert [ids(p) for p in (first,second,third)]==[[1,2],[4,6],[7,8]]
        assert first['has_more'] and third['next_cursor'] is None and not third['has_more']


def test_descending_and_deleted_boundary(db):
    pager=CursorPaginator(b'a'*32)
    with db.transaction() as s:
        opts={'scope':'owner:7:descending','per_page':2,'descending':True}
        first=pager.page(CursorProduct,s,CursorProduct.owner==7,**opts)
        CursorProduct.find(s,7).delete(s)
        second=pager.page(CursorProduct,s,CursorProduct.owner==7,cursor=first['next_cursor'],**opts)
        assert ids(first)==[8,7] and ids(second)==[6,4]


def test_tampering_scope_direction_and_expiry(db,monkeypatch):
    monkeypatch.setattr('pyweb.security.time.time',lambda:1000)
    pager=CursorPaginator(b'a'*32,ttl=10)
    with db.transaction() as s:
        opts={'scope':'owner:7','per_page':2}
        token=pager.page(CursorProduct,s,CursorProduct.owner==7,**opts)['next_cursor']
        for changes in ({'scope':'owner:8'},{'per_page':3},{'descending':True}):
            with pytest.raises(ValueError):pager.page(CursorProduct,s,CursorProduct.owner==7,cursor=token,**{**opts,**changes})
        changed=token[:-1]+('0' if token[-1]!='0' else '1')
        with pytest.raises(ValueError):pager.page(CursorProduct,s,cursor=changed,**opts)
        with pytest.raises(ValueError):CursorPaginator(b'b'*32).page(CursorProduct,s,cursor=token,**opts)
        monkeypatch.setattr('pyweb.security.time.time',lambda:1010)
        with pytest.raises(ValueError):pager.page(CursorProduct,s,cursor=token,**opts)


def test_empty_page_and_invalid_configuration(db):
    pager=CursorPaginator(b'a'*32)
    with db.transaction() as s:
        result=pager.page(CursorProduct,s,CursorProduct.owner==999,scope='owner:999')
        assert result=={'data':[],'per_page':20,'has_more':False,'next_cursor':None}
        with pytest.raises(ValueError):pager.page(CursorProduct,s,scope='x',per_page=101)
        with pytest.raises(ValueError):pager.page(CursorNaturalKey,s,scope='x')
        with pytest.raises(ValueError):pager.page(CursorProduct,s,scope='x',cursor='x'*4097)
    with pytest.raises(ValueError):CursorPaginator(b'short')
