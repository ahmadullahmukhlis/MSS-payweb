import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.model_lifecycle import first_or_new,first_or_create


class BetaDefaultLookupRecord(Model):
    __tablename__="beta_default_lookup_record"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]


@pytest.mark.parametrize("helper",[first_or_new,first_or_create])
def test_invalid_defaults_fail_before_query_construction(monkeypatch,helper):
    def unexpected(*args,**kwargs):
        pytest.fail("unexpected query access")
    monkeypatch.setattr(BetaDefaultLookupRecord,"query",unexpected)
    with pytest.raises(ValueError,match="Invalid fields"):
        helper(BetaDefaultLookupRecord,object(),{"name":"Ada"},{"id":1},allowed=["name"])
    with pytest.raises(ValueError,match="Defaults cannot override lookup"):
        helper(BetaDefaultLookupRecord,object(),{"name":"Ada"},{"name":"Other"},allowed=["name"])
