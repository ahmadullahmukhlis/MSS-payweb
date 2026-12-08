import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.database_transactional_chunk_insert import insert_rows

class BatchInsertSample(Model):
    __tablename__="test_batch_insert_sample"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

def test_insert():
    db=Database("sqlite://")
    BatchInsertSample.__table__.create(db.engine)
    with db.transaction() as s:
        with pytest.raises(ValueError):insert_rows(s,BatchInsertSample,[{"name":"x"},{"id":2}],allowed=["name"])
        assert BatchInsertSample.query(s).count()==0
        rows=insert_rows(s,BatchInsertSample,[{"name":"a"},{"name":"b"}],allowed=["name"])
        assert len(rows)==2 and all(row.id for row in rows)
