from pyweb.testing_database_assertions import DatabaseAssertions

def test_assert_min():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    class Base(DeclarativeBase): pass
    class Item(Base):
        __tablename__='items'
        id:Mapped[int]=mapped_column(primary_key=True)
        qty:Mapped[int]
        category:Mapped[str]
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine)
    session=Session(engine)
    session.add_all([Item(qty=2,category='a'),Item(qty=4,category='a')]);session.commit()
    a=DatabaseAssertions(session,Item)
    assert a.assert_min('qty',2) is a

def test_assert_max():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    class Base(DeclarativeBase): pass
    class Item(Base):
        __tablename__='items'
        id:Mapped[int]=mapped_column(primary_key=True)
        qty:Mapped[int]
        category:Mapped[str]
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine)
    session=Session(engine)
    session.add_all([Item(qty=2,category='a'),Item(qty=4,category='a')]);session.commit()
    a=DatabaseAssertions(session,Item)
    assert a.assert_max('qty',4) is a

def test_assert_average():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    class Base(DeclarativeBase): pass
    class Item(Base):
        __tablename__='items'
        id:Mapped[int]=mapped_column(primary_key=True)
        qty:Mapped[int]
        category:Mapped[str]
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine)
    session=Session(engine)
    session.add_all([Item(qty=2,category='a'),Item(qty=4,category='a')]);session.commit()
    a=DatabaseAssertions(session,Item)
    assert a.assert_average('qty',3) is a

def test_assert_at_least():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    class Base(DeclarativeBase): pass
    class Item(Base):
        __tablename__='items'
        id:Mapped[int]=mapped_column(primary_key=True)
        qty:Mapped[int]
        category:Mapped[str]
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine)
    session=Session(engine)
    session.add_all([Item(qty=2,category='a'),Item(qty=4,category='a')]);session.commit()
    a=DatabaseAssertions(session,Item)
    assert a.assert_at_least(1) is a

def test_assert_at_most():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    class Base(DeclarativeBase): pass
    class Item(Base):
        __tablename__='items'
        id:Mapped[int]=mapped_column(primary_key=True)
        qty:Mapped[int]
        category:Mapped[str]
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine)
    session=Session(engine)
    session.add_all([Item(qty=2,category='a'),Item(qty=4,category='a')]);session.commit()
    a=DatabaseAssertions(session,Item)
    assert a.assert_at_most(2) is a

def test_assert_unique():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    class Base(DeclarativeBase): pass
    class Item(Base):
        __tablename__='items'
        id:Mapped[int]=mapped_column(primary_key=True)
        qty:Mapped[int]
        category:Mapped[str]
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine)
    session=Session(engine)
    session.add_all([Item(qty=2,category='a'),Item(qty=4,category='a')]);session.commit()
    a=DatabaseAssertions(session,Item)
    assert a.assert_unique('qty') is a

def test_assert_all_nonnull():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    class Base(DeclarativeBase): pass
    class Item(Base):
        __tablename__='items'
        id:Mapped[int]=mapped_column(primary_key=True)
        qty:Mapped[int]
        category:Mapped[str]
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine)
    session=Session(engine)
    session.add_all([Item(qty=2,category='a'),Item(qty=4,category='a')]);session.commit()
    a=DatabaseAssertions(session,Item)
    assert a.assert_all_nonnull('qty') is a

def test_assert_values():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    class Base(DeclarativeBase): pass
    class Item(Base):
        __tablename__='items'
        id:Mapped[int]=mapped_column(primary_key=True)
        qty:Mapped[int]
        category:Mapped[str]
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine)
    session=Session(engine)
    session.add_all([Item(qty=2,category='a'),Item(qty=4,category='a')]);session.commit()
    a=DatabaseAssertions(session,Item)
    assert a.assert_values('qty',[2,4],order_by='id') is a

def test_assert_group_counts():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    class Base(DeclarativeBase): pass
    class Item(Base):
        __tablename__='items'
        id:Mapped[int]=mapped_column(primary_key=True)
        qty:Mapped[int]
        category:Mapped[str]
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine)
    session=Session(engine)
    session.add_all([Item(qty=2,category='a'),Item(qty=4,category='a')]);session.commit()
    a=DatabaseAssertions(session,Item)
    assert a.assert_group_counts('category',{'a':2}) is a

def test_assert_missing_values():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
    class Base(DeclarativeBase): pass
    class Item(Base):
        __tablename__='items'
        id:Mapped[int]=mapped_column(primary_key=True)
        qty:Mapped[int]
        category:Mapped[str]
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine)
    session=Session(engine)
    session.add_all([Item(qty=2,category='a'),Item(qty=4,category='a')]);session.commit()
    a=DatabaseAssertions(session,Item)
    assert a.assert_missing_values('qty',[1,3]) is a
