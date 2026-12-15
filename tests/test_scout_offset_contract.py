from pyweb.scout_hydration import search_models
from pyweb.scout import MeiliEngine
from pyweb.database import Model
import pytest

def test_out_of_range_offset_rejected_before_mapping():
    engine=object.__new__(MeiliEngine)
    with pytest.raises(ValueError,match="Invalid search page"):
        search_models(None,engine,Model,None,"query",scope=lambda u:None,project=lambda r:r,offset=10001)
