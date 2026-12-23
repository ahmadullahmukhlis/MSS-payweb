
import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.cursor_pagination import CursorPaginator

class CursorTraversalRow(Model):
    __tablename__="cursor_traversal_row_20261223"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]

def test_cursor_traversal():
    db=Database("sqlite://")
    CursorTraversalRow.__table__.create(db.engine)
    p=CursorPaginator(b"x"*32)
    try:
        with db.transaction() as s:
            for i,owner in [(1,1),(2,2),(3,1),(4,1)]:
                CursorTraversalRow.create(s,id=i,owner=owner)
            args=(CursorTraversalRow,s,CursorTraversalRow.owner==1)
            first=p.first_page(*args,scope="owner:1",per_page=1)
            assert first["data"][0].id==1
            assert p.resume_page(*args,scope="owner:1",per_page=1,cursor=first["next_cursor"])["data"][0].id==3
            assert [row.id for row in p.collect(*args,scope="owner:1",per_page=2)]==[1,3,4]
            assert len(list(p.pages(*args,scope="owner:1",per_page=2)))==2
            assert p.project_page(*args,scope="owner:1",project=lambda row:row.id)["data"]==[1,3,4]
            assert p.first_item(*args,scope="owner:1",descending=True).id==4
            assert p.has_items(*args,scope="owner:1")
            assert p.page_ids(*args,scope="owner:1")["data"]==[1,3,4]
            assert p.cursor_metadata(first)["count"]==1
            assert [page["data"] for page in p.map_pages(*args,scope="owner:1",project=lambda row:row.id,per_page=2)]==[[1,3],[4]]
            with pytest.raises(ValueError):
                p.collect(*args,scope="owner:1",maximum=2)
    finally:
        db.dispose()
