from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_query_window_ranking import ranked_records
class RankingItem(Model):
    __tablename__="ranking_items_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    group:Mapped[str]
    score:Mapped[int]
def test_rank():
    db=Database("sqlite://")
    RankingItem.__table__.create(db.engine)
    with db.transaction() as s:
        RankingItem.create(s,group="a",score=10)
        RankingItem.create(s,group="a",score=20)
        RankingItem.create(s,group="b",score=100)
        q=RankingItem.query(s).where("group","a")
        assert ranked_records(q,fields=["score"],order_by="score",descending=True)==[{"score":20,"row_rank":1},{"score":10,"row_rank":2}]
