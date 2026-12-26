import pytest
from pyweb.telescope_retention import retention_preview_readiness

def test_readiness():
    preview={"digest":"a"*64,"tables":{"requests":{"eligible":3,"more":True,"cutoff":100},"watchers":{"eligible":2,"more":False,"cutoff":90}}}
    result=retention_preview_readiness(preview)
    assert result["eligible"]==5 and not result["complete"]
    assert result["incomplete_tables"]==("requests",)
    with pytest.raises(ValueError):retention_preview_readiness({**preview,"digest":"bad"})
    preview["tables"]["requests"]["more"]=False
    assert retention_preview_readiness(preview)["complete"]
