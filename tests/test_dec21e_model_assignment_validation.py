from pyweb.model_tools import fillable_fields,is_fillable,unfillable_fields,fillable_values,cast_fields,fill_checked,fill_if_missing,fillable_snapshot,assignment_diff,fill_many

def test_fillable_fields():
    from sqlalchemy import Integer,String
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
    class Base(DeclarativeBase): pass
    class Item(Base):
        __tablename__='items'
        id:Mapped[int]=mapped_column(primary_key=True)
        name:Mapped[str]=mapped_column(String)
        quantity:Mapped[int]=mapped_column(Integer)
        __fillable__=('name','quantity')
        __casts__={'quantity':int}
    item=Item(name='A',quantity=1)
    assert fillable_fields(Item)==('name','quantity')

def test_is_fillable():
    from sqlalchemy import Integer,String
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
    class Base(DeclarativeBase): pass
    class Item(Base):
        __tablename__='items'
        id:Mapped[int]=mapped_column(primary_key=True)
        name:Mapped[str]=mapped_column(String)
        quantity:Mapped[int]=mapped_column(Integer)
        __fillable__=('name','quantity')
        __casts__={'quantity':int}
    item=Item(name='A',quantity=1)
    assert is_fillable(item,'name') and not is_fillable(item,'id')

def test_unfillable_fields():
    from sqlalchemy import Integer,String
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
    class Base(DeclarativeBase): pass
    class Item(Base):
        __tablename__='items'
        id:Mapped[int]=mapped_column(primary_key=True)
        name:Mapped[str]=mapped_column(String)
        quantity:Mapped[int]=mapped_column(Integer)
        __fillable__=('name','quantity')
        __casts__={'quantity':int}
    item=Item(name='A',quantity=1)
    assert unfillable_fields(item,{'name':'B','id':2})==('id',)

def test_fillable_values():
    from sqlalchemy import Integer,String
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
    class Base(DeclarativeBase): pass
    class Item(Base):
        __tablename__='items'
        id:Mapped[int]=mapped_column(primary_key=True)
        name:Mapped[str]=mapped_column(String)
        quantity:Mapped[int]=mapped_column(Integer)
        __fillable__=('name','quantity')
        __casts__={'quantity':int}
    item=Item(name='A',quantity=1)
    assert fillable_values(item,{'name':'B','id':2})=={'name':'B'}

def test_cast_fields():
    from sqlalchemy import Integer,String
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
    class Base(DeclarativeBase): pass
    class Item(Base):
        __tablename__='items'
        id:Mapped[int]=mapped_column(primary_key=True)
        name:Mapped[str]=mapped_column(String)
        quantity:Mapped[int]=mapped_column(Integer)
        __fillable__=('name','quantity')
        __casts__={'quantity':int}
    item=Item(name='A',quantity=1)
    assert cast_fields(item,{'quantity':'3'})=={'quantity':3}

def test_fill_checked():
    from sqlalchemy import Integer,String
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
    class Base(DeclarativeBase): pass
    class Item(Base):
        __tablename__='items'
        id:Mapped[int]=mapped_column(primary_key=True)
        name:Mapped[str]=mapped_column(String)
        quantity:Mapped[int]=mapped_column(Integer)
        __fillable__=('name','quantity')
        __casts__={'quantity':int}
    item=Item(name='A',quantity=1)
    assert fill_checked(item,{'quantity':'5'}).quantity==5

def test_fill_if_missing():
    from sqlalchemy import Integer,String
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
    class Base(DeclarativeBase): pass
    class Item(Base):
        __tablename__='items'
        id:Mapped[int]=mapped_column(primary_key=True)
        name:Mapped[str]=mapped_column(String)
        quantity:Mapped[int]=mapped_column(Integer)
        __fillable__=('name','quantity')
        __casts__={'quantity':int}
    item=Item(name='A',quantity=1)
    assert fill_if_missing(item,{'name':'B'}).name=='A'

def test_fillable_snapshot():
    from sqlalchemy import Integer,String
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
    class Base(DeclarativeBase): pass
    class Item(Base):
        __tablename__='items'
        id:Mapped[int]=mapped_column(primary_key=True)
        name:Mapped[str]=mapped_column(String)
        quantity:Mapped[int]=mapped_column(Integer)
        __fillable__=('name','quantity')
        __casts__={'quantity':int}
    item=Item(name='A',quantity=1)
    assert fillable_snapshot(item)=={'name':'A','quantity':1}

def test_assignment_diff():
    from sqlalchemy import Integer,String
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
    class Base(DeclarativeBase): pass
    class Item(Base):
        __tablename__='items'
        id:Mapped[int]=mapped_column(primary_key=True)
        name:Mapped[str]=mapped_column(String)
        quantity:Mapped[int]=mapped_column(Integer)
        __fillable__=('name','quantity')
        __casts__={'quantity':int}
    item=Item(name='A',quantity=1)
    assert assignment_diff(item,{'quantity':'2'})=={'quantity':{'before':1,'after':2}}

def test_fill_many():
    from sqlalchemy import Integer,String
    from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
    class Base(DeclarativeBase): pass
    class Item(Base):
        __tablename__='items'
        id:Mapped[int]=mapped_column(primary_key=True)
        name:Mapped[str]=mapped_column(String)
        quantity:Mapped[int]=mapped_column(Integer)
        __fillable__=('name','quantity')
        __casts__={'quantity':int}
    item=Item(name='A',quantity=1)
    assert fill_many([item],[{'name':'B'}])[0].name=='B'
