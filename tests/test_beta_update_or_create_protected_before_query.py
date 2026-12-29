import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.model_lifecycle import update_or_create


class BetaProtectedUpdateRecord(Model):
    __tablename__="beta_protected_update_record"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]


def test_protected_update_rejected_before_query_access(monkeypatch):
    def unexpected(*args,**kwargs):
        pytest.fail("unexpected query access")
    monkeypatch.setattr(BetaProtectedUpdateRecord,"query",unexpected)
    with pytest.raises(ValueError,match="Protected fields"):
        update_or_create(BetaProtectedUpdateRecord,object(),{"name":"Ada"},{"id":5},allowed=["id","name"])
    with pytest.raises(ValueError,match="Invalid fields"):
        update_or_create(BetaProtectedUpdateRecord,object(),{"name":"Ada"},{"name":"Other"},allowed=[])
