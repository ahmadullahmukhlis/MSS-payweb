import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.nova_resources import Resource,AdminResources
from pyweb.nova_filters import filtered_page
class RangeRecord(Model):
    __tablename__="test_nova_range_records"
    id:Mapped[int]=mapped_column(primary_key=True)
def test_oversized_filter_fails_before_query():
    service=AdminResources(None,{"records":Resource(RangeRecord,("id",),lambda u:RangeRecord.id>0,lambda *a:True)})
    for value in (2**63,-2**63-1):
        with pytest.raises(ValueError,match="Invalid filter value"):filtered_page(service,1,"records",{"id":value},allowed={"id":int})
