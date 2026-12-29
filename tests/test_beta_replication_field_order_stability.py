from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.model_lifecycle import replicate


class BetaOrderedReplica(Model):
    __tablename__="beta_ordered_replica"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    note:Mapped[str]
    def __init__(self,**kwargs):
        self.received_order=tuple(kwargs)
        super().__init__(**kwargs)


def test_replication_preserves_explicit_field_order_with_overrides():
    source=BetaOrderedReplica(id=1,name="Ada",note="old")
    for names in (["name","note"],["note","name"]):
        copy=replicate(source,allowed=iter(names),overrides={"note":"new"})
        assert copy.received_order==tuple(names)
        assert copy.name=="Ada"
        assert copy.note=="new"
        assert copy.id is None
