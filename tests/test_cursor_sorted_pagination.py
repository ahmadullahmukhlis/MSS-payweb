import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.cursor_sorted_pagination import SortedCursorPaginator

class Row(Model):
    __tablename__="sorted_cursor_pagination_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    priority:Mapped[int]
    owner:Mapped[int]
    visible:Mapped[bool]
    __query_scopes__=(lambda model,session:model.visible.is_(True),)

def test_ties_mixed_sort_and_backward():
    db=Database("sqlite://")
    Row.__table__.create(db.engine)
    p=SortedCursorPaginator(b"x"*32)
    with db.transaction() as s:
        s.add_all([Row(id=i,priority=priority,owner=owner,visible=visible)
                   for i,priority,owner,visible in ((1,3,1,True),(2,3,1,True),(3,2,1,True),
                   (4,1,1,True),(5,4,2,True),(6,5,1,False))])
        s.flush()
        def page(cursor=None):
            return p.page(Row,s,Row.owner==1,scope="owner:1",
                          order=[("priority","desc"),("id","asc")],per_page=2,cursor=cursor)
        first=page()
        assert [r.id for r in first["data"]]==[1,2]
        assert first["previous_cursor"] is None
        second=page(first["next_cursor"])
        assert [r.id for r in second["data"]]==[3,4]
        assert second["next_cursor"] is None
        previous=page(second["previous_cursor"])
        assert [r.id for r in previous["data"]]==[1,2]
        assert previous["previous_cursor"] is None

def test_scope_and_order_binding():
    db=Database("sqlite://")
    Row.__table__.create(db.engine)
    p=SortedCursorPaginator(b"x"*32)
    with db.transaction() as s:
        s.add_all([Row(id=i,priority=1,owner=1,visible=True) for i in (1,2)])
        s.flush()
        options={"scope":"owner:1","order":[("priority","desc")],"per_page":1}
        first=p.page(Row,s,Row.owner==1,**options)
        assert first["data"][0].id==2
        for change in ({"scope":"owner:2"},{"order":[("priority","asc")]},{"per_page":2}):
            with pytest.raises(ValueError):
                p.page(Row,s,Row.owner==1,cursor=first["next_cursor"],**{**options,**change})
        with pytest.raises(ValueError):
            p.page(Row,s,**options)
        with pytest.raises(ValueError):
            p.page(Row,s,Row.owner==1,**{**options,"order":[("visible","asc")]})
