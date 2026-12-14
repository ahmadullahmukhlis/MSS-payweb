import pytest
from pyweb.scout import MeiliEngine
from pyweb.scout_settings import configure_index

class Engine(MeiliEngine):
    def __init__(self):self.index="products";self.fields=frozenset({"id","name","price"});self.calls=[]
    def _call(self,*args,**kwargs):
        self.calls.append((args,kwargs));return {"taskUid":8}

def test_settings_are_explicit_and_authorized():
    e=Engine()
    with pytest.raises(ValueError):configure_index(e,1,lambda *a:True,searchable=["secret"])
    with pytest.raises(ValueError):configure_index(e,1,lambda *a:True,searchable=["name","name"])
    with pytest.raises(PermissionError):configure_index(e,1,lambda *a:False,searchable=["name"])
    assert not e.calls
    assert configure_index(e,1,lambda *a:True,searchable=["name"],filterable=["price"],sortable=["price"])==8
    assert e.calls==[(("PATCH","/indexes/products/settings"),{"json":{"searchableAttributes":["name"],"filterableAttributes":["price"],"sortableAttributes":["price"]}})]
