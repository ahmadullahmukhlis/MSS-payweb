from pyweb.advanced import Search
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model

class SearchCompositionProduct(Model):
    __tablename__='dec21d_search_composition_product'
    id:Mapped[int]=mapped_column(primary_key=True)
    title:Mapped[str]
    notes:Mapped[str]


def test_query_all():
    db=Database('sqlite://');SearchCompositionProduct.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([SearchCompositionProduct(id=1,title='Red Apple',notes='fruit'),SearchCompositionProduct(id=2,title='Blue',notes='apple')]);session.flush()
        s=Search(SearchCompositionProduct,['title','notes'])
        assert s.query_all(session,['red','apple']).count()==1

def test_query_any():
    db=Database('sqlite://');SearchCompositionProduct.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([SearchCompositionProduct(id=1,title='Red Apple',notes='fruit'),SearchCompositionProduct(id=2,title='Blue',notes='apple')]);session.flush()
        s=Search(SearchCompositionProduct,['title','notes'])
        assert s.query_any(session,['red','blue']).count()==2

def test_in_fields():
    db=Database('sqlite://');SearchCompositionProduct.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([SearchCompositionProduct(id=1,title='Red Apple',notes='fruit'),SearchCompositionProduct(id=2,title='Blue',notes='apple')]);session.flush()
        s=Search(SearchCompositionProduct,['title','notes'])
        assert s.in_fields('title').query(session,'apple').count()==1

def test_exact():
    db=Database('sqlite://');SearchCompositionProduct.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([SearchCompositionProduct(id=1,title='Red Apple',notes='fruit'),SearchCompositionProduct(id=2,title='Blue',notes='apple')]);session.flush()
        s=Search(SearchCompositionProduct,['title','notes'])
        assert s.exact(session,'apple').count()==1

def test_prefix():
    db=Database('sqlite://');SearchCompositionProduct.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([SearchCompositionProduct(id=1,title='Red Apple',notes='fruit'),SearchCompositionProduct(id=2,title='Blue',notes='apple')]);session.flush()
        s=Search(SearchCompositionProduct,['title','notes'])
        assert s.prefix(session,'red').count()==1

def test_suffix():
    db=Database('sqlite://');SearchCompositionProduct.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([SearchCompositionProduct(id=1,title='Red Apple',notes='fruit'),SearchCompositionProduct(id=2,title='Blue',notes='apple')]);session.flush()
        s=Search(SearchCompositionProduct,['title','notes'])
        assert s.suffix(session,'apple').count()==2

def test_exclude():
    db=Database('sqlite://');SearchCompositionProduct.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([SearchCompositionProduct(id=1,title='Red Apple',notes='fruit'),SearchCompositionProduct(id=2,title='Blue',notes='apple')]);session.flush()
        s=Search(SearchCompositionProduct,['title','notes'])
        assert s.exclude(session,'red').count()==1

def test_count():
    db=Database('sqlite://');SearchCompositionProduct.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([SearchCompositionProduct(id=1,title='Red Apple',notes='fruit'),SearchCompositionProduct(id=2,title='Blue',notes='apple')]);session.flush()
        s=Search(SearchCompositionProduct,['title','notes'])
        assert s.count(session,'apple')==2

def test_page():
    db=Database('sqlite://');SearchCompositionProduct.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([SearchCompositionProduct(id=1,title='Red Apple',notes='fruit'),SearchCompositionProduct(id=2,title='Blue',notes='apple')]);session.flush()
        s=Search(SearchCompositionProduct,['title','notes'])
        assert s.page(session,'apple')['total']==2

def test_exists():
    db=Database('sqlite://');SearchCompositionProduct.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([SearchCompositionProduct(id=1,title='Red Apple',notes='fruit'),SearchCompositionProduct(id=2,title='Blue',notes='apple')]);session.flush()
        s=Search(SearchCompositionProduct,['title','notes'])
        assert s.exists(session,'apple')
