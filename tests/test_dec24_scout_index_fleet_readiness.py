import pytest
from pyweb.scout import MeiliEngine
from pyweb.scout_health import index_fleet_readiness

class Engine(MeiliEngine):
    def __init__(self,name,error=False):
        self.index=name
        self.fields={"id","title"}
        self.calls=0
        self.error=error
    def _call(self,*args):
        self.calls+=1
        if self.error:
            raise OSError("provider unavailable")
        return {"numberOfDocuments":5,"isIndexing":False,"fieldDistribution":{"title":4}}

def test_individual_policies_and_unavailable():
    engines=[Engine("a"),Engine("b"),Engine("c",True)]
    result=index_fleet_readiness(engines,"u",lambda *a:True,policies={
        "a":{"thresholds":{"title":.8}},"b":{"minimum_documents":6},"c":{}})
    assert result["unready"]==("b","c")
    assert result["indexes"]["a"]["ready"]
    assert result["indexes"]["c"]=={"available":False,"ready":False,"error_type":"OSError"}
    assert not result["ready"]

def test_preflight_authorization_and_policy_validation():
    a,b=Engine("a"),Engine("b")
    with pytest.raises(PermissionError):
        index_fleet_readiness([a,b],"u",lambda u,k:k=="a",policies={"a":{},"b":{}})
    with pytest.raises(ValueError):
        index_fleet_readiness([a,b],"u",lambda *a:True,policies={"a":{},"b":{"required":["unknown"]}})
    assert a.calls==b.calls==0

def test_all_ready():
    result=index_fleet_readiness([Engine("a")],"u",lambda *a:True,policies={"a":{"required":["title"]}})
    assert result["ready"]
    assert result["unready"]==()

def test_async_policy_is_not_ignored():
    async def authorize(*args):
        return True
    a=Engine("a")
    with pytest.raises(TypeError):
        index_fleet_readiness([a],"u",authorize,policies={"a":{}})
    assert not a.calls
