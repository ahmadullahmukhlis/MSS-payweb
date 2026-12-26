import pytest
from itertools import repeat
from sqlalchemy import create_engine,MetaData,Table,Column,Integer,select
from pyweb.orm_pivot_attach_rows import attach_rows

def test_bounded_attachment():
    engine=create_engine("sqlite://")
    metadata=MetaData()
    table=Table("links",metadata,Column("parent",Integer),Column("related",Integer))
    metadata.create_all(engine)
    with engine.begin() as connection:
        with pytest.raises(ValueError):attach_rows(connection,table,"parent","related",1,repeat(2))
        assert connection.execute(select(table)).all()==[]
        assert attach_rows(connection,table,"parent","related",1,[2,2,3])==2
        assert len(connection.execute(select(table)).all())==2
