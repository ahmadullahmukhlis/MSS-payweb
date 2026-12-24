import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.cursor_sorted_pagination import SortedCursorPaginator


class Item(Model):
    __tablename__="sorted_cursor_traversal_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    priority:Mapped[int]
    owner:Mapped[int]


@pytest.fixture
def inventory():
    db=Database("sqlite://")
    Item.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([Item(id=i,priority=10-i//2,owner=1) for i in range(1,7)])
        s.add(Item(id=7,priority=100,owner=2))
        s.flush()
        yield SortedCursorPaginator(b"x"*32),s


OPTIONS={"scope":"owner:1","order":[("priority","desc"),("id","asc")],"per_page":2}


def test_forward_pages(inventory):
    p,s=inventory
    rows=list(p.pages(Item,s,Item.owner==1,**OPTIONS))
    assert [[r.id for r in v["data"]] for v in rows]==[[1,2],[3,4],[5,6]]


def test_forward_collect(inventory):
    p,s=inventory
    assert [r.id for r in p.collect(Item,s,Item.owner==1,**OPTIONS)]==list(range(1,7))


def test_backward_collect(inventory):
    p,s=inventory
    pages=list(p.pages(Item,s,Item.owner==1,**OPTIONS))
    assert [r.id for r in p.collect(Item,s,Item.owner==1,**OPTIONS,
        cursor=pages[-1]["previous_cursor"],backward=True)]==[4,3,2,1]


def test_direction_validation(inventory):
    p,s=inventory
    first=p.page(Item,s,Item.owner==1,**OPTIONS)
    with pytest.raises(ValueError):
        list(p.pages(Item,s,Item.owner==1,**OPTIONS,cursor=first["next_cursor"],backward=True))


def test_page_budget(inventory):
    p,s=inventory
    with pytest.raises(ValueError,match="Page budget"):
        list(p.pages(Item,s,Item.owner==1,**OPTIONS,maximum_pages=1))


def test_record_budget(inventory):
    p,s=inventory
    with pytest.raises(ValueError,match="Record budget"):
        p.collect(Item,s,Item.owner==1,**OPTIONS,maximum=3)


def test_projection(inventory):
    p,s=inventory
    page=p.project_page(Item,s,Item.owner==1,**OPTIONS,project=lambda v:v.id)
    assert page["data"]==[1,2] and page["next_cursor"]


def test_page_ids(inventory):
    p,s=inventory
    assert p.page_ids(Item,s,Item.owner==1,**OPTIONS)["data"]==[1,2]


def test_first_and_presence(inventory):
    p,s=inventory
    options={k:v for k,v in OPTIONS.items() if k!="per_page"}
    assert p.first_item(Item,s,Item.owner==1,**options).id==1
    assert not p.has_items(Item,s,Item.owner==0,**options)


def test_map_pages(inventory):
    p,s=inventory
    rows=list(p.map_pages(Item,s,Item.owner==1,**OPTIONS,project=lambda row:row.id))
    assert [v["data"] for v in rows]==[[1,2],[3,4],[5,6]]
