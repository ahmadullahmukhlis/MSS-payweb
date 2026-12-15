from unittest.mock import Mock
import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb.scout import MeiliEngine
from pyweb.scout_hydration import search_models

class ScoutScoped925(Model):
    __tablename__="scout_scoped_925"
    id:Mapped[int]=mapped_column(primary_key=True)

@pytest.mark.parametrize("scope",[None,True,False])
def test_scope_shortcuts_never_reach_search(scope):
    engine=object.__new__(MeiliEngine)
    engine.search=Mock()
    with pytest.raises(PermissionError,match="Scope required"):
        search_models(None,engine,ScoutScoped925,1,"query",scope=lambda u:scope,project=lambda r:r.id)
    engine.search.assert_not_called()
