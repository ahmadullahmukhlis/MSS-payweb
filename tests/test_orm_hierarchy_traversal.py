import pytest
from sqlalchemy import create_engine, ForeignKey
from sqlalchemy.orm import Session, Mapped, mapped_column
from pyweb.database import Model, SoftDeletes
from pyweb.orm_hierarchy_traversal import Hierarchy


class Category(Model,SoftDeletes):
    __tablename__="test_hierarchy_category"
    id:Mapped[int]=mapped_column(primary_key=True)
    parent_id:Mapped[int|None]=mapped_column(ForeignKey("test_hierarchy_category.id"))
    tenant:Mapped[int]=mapped_column()


@pytest.fixture
def session():
    engine=create_engine("sqlite://")
    Category.__table__.create(engine)
    with Session(engine) as s:
        s.add_all([Category(id=1,tenant=1),Category(id=2,parent_id=1,tenant=1),
                   Category(id=3,parent_id=1,tenant=1),Category(id=4,parent_id=2,tenant=1),
                   Category(id=5,parent_id=2,tenant=2),Category(id=6,parent_id=5,tenant=1)])
        s.commit()
        yield s
    engine.dispose()


def tree(session,**kwargs):
    return Hierarchy(Category.query(session).where("tenant",1),"parent_id",
                     actor="operator",authorize=lambda a,n:True,**kwargs)


def test_scoped_descendants_and_ancestors(session):
    service=tree(session)
    assert [(n.id,n.depth) for n in service.descendants(1)]==[(2,1),(3,1),(4,2)]
    assert [n.id for n in service.ancestors(4,include_root=True)]==[4,2,1]
    assert service.ancestors(6)==()
    with pytest.raises(LookupError):
        service.descendants(5)


def test_soft_delete_boundary(session):
    session.get(Category,2).delete(session)
    assert [n.id for n in tree(session).descendants(1)]==[3]


def test_cycle_and_limits(session):
    with pytest.raises(ValueError):
        tree(session,max_depth=1).descendants(1)
    with pytest.raises(ValueError):
        tree(session,max_nodes=2).descendants(1)
    session.get(Category,1).parent_id=4
    session.flush()
    with pytest.raises(ValueError,match="cycle"):
        tree(session).descendants(1)
    with pytest.raises(ValueError,match="cycle"):
        tree(session).ancestors(1)


def test_policy(session):
    service=Hierarchy(Category.query(session),"parent_id",actor="operator",
                      authorize=lambda a,n:n.id!=2)
    with pytest.raises(PermissionError):
        service.descendants(1)
    with pytest.raises(ValueError):
        Hierarchy(Category.query(session),"tenant",actor="operator",authorize=lambda *a:True)
