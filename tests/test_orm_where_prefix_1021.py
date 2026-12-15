from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy import String
from pyweb.database import Database,Model

class PrefixRecord1021(Model):
    __tablename__="prefix_records_1021"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String(50))

def test_literal_wildcards_are_escaped():
    db=Database("sqlite:///:memory:")
    PrefixRecord1021.__table__.create(db.engine)
    with db.transaction() as s:
        for name in ("a%tail","abtail","head_a","headba"):
            s.add(PrefixRecord1021(name=name))
        s.flush()
        assert [x.name for x in PrefixRecord1021.query(s).where_starts_with("name","a%").get()]==["a%tail"]
        assert [x.name for x in PrefixRecord1021.query(s).where_ends_with("name","_a").get()]==["head_a"]
    db.engine.dispose()
