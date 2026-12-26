from itertools import repeat
import pytest
from sqlalchemy import create_engine,Table,Column,Integer,MetaData,select
from sqlalchemy.orm import Session
from pyweb.orm_keyset_query import keyset_read_page,keyset_order,keyset_position

def test_generator_order():
    engine=create_engine("sqlite://")
    meta=MetaData()
    t=Table("generator_keyset",meta,Column("id",Integer,primary_key=True))
    meta.create_all(engine)
    with Session(engine) as s:
        s.execute(t.insert(),[{"id":1},{"id":2},{"id":3}])
        result=keyset_read_page(s,select(t),iter([t.c.id]),iter(["asc"]),limit=2)
        assert result["data"]==[{"id":1},{"id":2}]
        assert result["last"]==(2,) and result["has_more"]
    with pytest.raises(ValueError):keyset_order(repeat(t.c.id),repeat("asc"))
    with pytest.raises(ValueError):keyset_position([(t.c.id,"asc")],repeat(1))
    engine.dispose()
