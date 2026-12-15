import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model

class TemporalContract937(Model):
    __tablename__="temporal_contract_937"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column()

@pytest.mark.parametrize("method",["where_month","where_day"])
def test_calendar_filters_require_temporal_columns(method):
    q=TemporalContract937.query(None)
    with pytest.raises(TypeError,match="Expected date"):
        getattr(q,method)("name",1)
    with pytest.raises(ValueError,match="Unknown mapped column"):
        getattr(q,method)("unknown",1)
