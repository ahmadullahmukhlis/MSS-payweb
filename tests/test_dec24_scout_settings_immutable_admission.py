import pytest
from pyweb.scout import MeiliEngine
from pyweb.scout_settings import configure_index,read_index_settings,index_settings_drift,settings_verify

class Engine(MeiliEngine):
    def __init__(self):
        self.index="products"
        self.fields=frozenset({"id","name","price"})
        self.calls=[]
        self.current={"searchableAttributes":["name"],"filterableAttributes":["price"],
                      "sortableAttributes":[],"otherSetting":"ignored"}
    def _call(self,method,path,**options):
        self.calls.append((method,path,options))
        return self.current if method=="GET" else {"taskUid":1}

def test_authorizer_mutation_cannot_change_submitted_settings():
    engine=Engine()
    def authorize(actor,index,settings):
        settings["searchableAttributes"].append("*")
        settings["filterableAttributes"].clear()
        return True
    assert configure_index(engine,1,authorize,searchable=["name"],filterable=["price"])==1
    assert engine.calls[0][2]["json"]=={"searchableAttributes":["name"],
        "filterableAttributes":["price"],"sortableAttributes":[]}

def test_read_and_drift():
    e=Engine()
    current=read_index_settings(e,1,lambda *a:True)
    assert set(current)=={"searchableAttributes","filterableAttributes","sortableAttributes"}
    report=index_settings_drift(e,1,lambda *a:True,desired={**current,"sortableAttributes":["price"]})
    assert report["changes"]["sortableAttributes"]["added"]==("price",)
    assert report["expected"]!=report["target"]

def test_wildcard_and_missing_setting_rejected():
    e=Engine()
    e.current["searchableAttributes"]=["*"]
    with pytest.raises(ValueError):read_index_settings(e,1,lambda *a:True)
    del e.current["searchableAttributes"]
    with pytest.raises(ValueError):read_index_settings(e,1,lambda *a:True)

def test_denied_and_async_policy_before_provider():
    e=Engine()
    with pytest.raises(PermissionError):read_index_settings(e,1,lambda *a:False)
    async def auth(*args):return True
    with pytest.raises(TypeError):configure_index(e,1,auth,searchable=["name"])
    assert not e.calls

def test_nonascii_confirmation_rejected():
    e=Engine()
    assert not settings_verify(e.fields,{"searchableAttributes":["name"],"filterableAttributes":[],"sortableAttributes":[]},"é"*64)
