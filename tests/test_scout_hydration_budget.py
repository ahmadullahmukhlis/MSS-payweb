import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.scout import MeiliEngine
from pyweb.scout_hydration import search_models
class BudgetRecord(Model):
    __tablename__="test_scout_budget_records"
    id:Mapped[int]=mapped_column(primary_key=True)
class Engine(MeiliEngine):
    def __init__(self,hits):self.hits=hits
    def search(self,*a,**k):return self.hits
@pytest.mark.parametrize("hits",[None,{"id":"1"},[None],[{"id":"1"},{"id":"2"}]])
def test_invalid_provider_inventory_is_not_hydrated(hits):
    with pytest.raises(ValueError):search_models(None,Engine(hits),BudgetRecord,1,"term",scope=lambda u:BudgetRecord.id>0,project=lambda r:r.id,limit=1)
