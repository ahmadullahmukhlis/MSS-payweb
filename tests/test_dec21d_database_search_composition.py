from pyweb.advanced import Search

def test_query_all():
    from sqlalchemy.orm import Mapped,mapped_column
    from pyweb.database import Database,Model
    class Product(Model):
        __tablename__='dec21d_search_'+__import__('uuid').uuid4().hex
        id:Mapped[int]=mapped_column(primary_key=True)
        title:Mapped[str]
        notes:Mapped[str]
    db=Database('sqlite://');Product.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([Product(id=1,title='Red Apple',notes='fruit'),Product(id=2,title='Blue',notes='apple')]);session.flush()
        s=Search(Product,['title','notes'])
        assert s.query_all(session,['red','apple']).count()==1

def test_query_any():
    from sqlalchemy.orm import Mapped,mapped_column
    from pyweb.database import Database,Model
    class Product(Model):
        __tablename__='dec21d_search_'+__import__('uuid').uuid4().hex
        id:Mapped[int]=mapped_column(primary_key=True)
        title:Mapped[str]
        notes:Mapped[str]
    db=Database('sqlite://');Product.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([Product(id=1,title='Red Apple',notes='fruit'),Product(id=2,title='Blue',notes='apple')]);session.flush()
        s=Search(Product,['title','notes'])
        assert s.query_any(session,['red','blue']).count()==2

def test_in_fields():
    from sqlalchemy.orm import Mapped,mapped_column
    from pyweb.database import Database,Model
    class Product(Model):
        __tablename__='dec21d_search_'+__import__('uuid').uuid4().hex
        id:Mapped[int]=mapped_column(primary_key=True)
        title:Mapped[str]
        notes:Mapped[str]
    db=Database('sqlite://');Product.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([Product(id=1,title='Red Apple',notes='fruit'),Product(id=2,title='Blue',notes='apple')]);session.flush()
        s=Search(Product,['title','notes'])
        assert s.in_fields('title').query(session,'apple').count()==1

def test_exact():
    from sqlalchemy.orm import Mapped,mapped_column
    from pyweb.database import Database,Model
    class Product(Model):
        __tablename__='dec21d_search_'+__import__('uuid').uuid4().hex
        id:Mapped[int]=mapped_column(primary_key=True)
        title:Mapped[str]
        notes:Mapped[str]
    db=Database('sqlite://');Product.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([Product(id=1,title='Red Apple',notes='fruit'),Product(id=2,title='Blue',notes='apple')]);session.flush()
        s=Search(Product,['title','notes'])
        assert s.exact(session,'apple').count()==1

def test_prefix():
    from sqlalchemy.orm import Mapped,mapped_column
    from pyweb.database import Database,Model
    class Product(Model):
        __tablename__='dec21d_search_'+__import__('uuid').uuid4().hex
        id:Mapped[int]=mapped_column(primary_key=True)
        title:Mapped[str]
        notes:Mapped[str]
    db=Database('sqlite://');Product.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([Product(id=1,title='Red Apple',notes='fruit'),Product(id=2,title='Blue',notes='apple')]);session.flush()
        s=Search(Product,['title','notes'])
        assert s.prefix(session,'red').count()==1

def test_suffix():
    from sqlalchemy.orm import Mapped,mapped_column
    from pyweb.database import Database,Model
    class Product(Model):
        __tablename__='dec21d_search_'+__import__('uuid').uuid4().hex
        id:Mapped[int]=mapped_column(primary_key=True)
        title:Mapped[str]
        notes:Mapped[str]
    db=Database('sqlite://');Product.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([Product(id=1,title='Red Apple',notes='fruit'),Product(id=2,title='Blue',notes='apple')]);session.flush()
        s=Search(Product,['title','notes'])
        assert s.suffix(session,'apple').count()==2

def test_exclude():
    from sqlalchemy.orm import Mapped,mapped_column
    from pyweb.database import Database,Model
    class Product(Model):
        __tablename__='dec21d_search_'+__import__('uuid').uuid4().hex
        id:Mapped[int]=mapped_column(primary_key=True)
        title:Mapped[str]
        notes:Mapped[str]
    db=Database('sqlite://');Product.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([Product(id=1,title='Red Apple',notes='fruit'),Product(id=2,title='Blue',notes='apple')]);session.flush()
        s=Search(Product,['title','notes'])
        assert s.exclude(session,'red').count()==1

def test_count():
    from sqlalchemy.orm import Mapped,mapped_column
    from pyweb.database import Database,Model
    class Product(Model):
        __tablename__='dec21d_search_'+__import__('uuid').uuid4().hex
        id:Mapped[int]=mapped_column(primary_key=True)
        title:Mapped[str]
        notes:Mapped[str]
    db=Database('sqlite://');Product.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([Product(id=1,title='Red Apple',notes='fruit'),Product(id=2,title='Blue',notes='apple')]);session.flush()
        s=Search(Product,['title','notes'])
        assert s.count(session,'apple')==2

def test_page():
    from sqlalchemy.orm import Mapped,mapped_column
    from pyweb.database import Database,Model
    class Product(Model):
        __tablename__='dec21d_search_'+__import__('uuid').uuid4().hex
        id:Mapped[int]=mapped_column(primary_key=True)
        title:Mapped[str]
        notes:Mapped[str]
    db=Database('sqlite://');Product.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([Product(id=1,title='Red Apple',notes='fruit'),Product(id=2,title='Blue',notes='apple')]);session.flush()
        s=Search(Product,['title','notes'])
        assert s.page(session,'apple')['total']==2

def test_exists():
    from sqlalchemy.orm import Mapped,mapped_column
    from pyweb.database import Database,Model
    class Product(Model):
        __tablename__='dec21d_search_'+__import__('uuid').uuid4().hex
        id:Mapped[int]=mapped_column(primary_key=True)
        title:Mapped[str]
        notes:Mapped[str]
    db=Database('sqlite://');Product.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([Product(id=1,title='Red Apple',notes='fruit'),Product(id=2,title='Blue',notes='apple')]);session.flush()
        s=Search(Product,['title','notes'])
        assert s.exists(session,'apple')
