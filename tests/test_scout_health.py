import pytest
from pyweb.scout import MeiliEngine
from pyweb.scout_health import index_health
class Engine(MeiliEngine):
    def __init__(self):self.index="orders";self.fields={"id","title"};self.calls=[]
    def _call(self,*args):
        self.calls.append(args)
        return {"numberOfDocuments":5,"isIndexing":False,"fieldDistribution":{"title":4,"secret":5}}
def test_statistics_are_authorized_and_projected():
    e=Engine()
    with pytest.raises(PermissionError):index_health(e,1,lambda *a:False)
    assert not e.calls
    assert index_health(e,1,lambda *a:True)=={"index":"orders","documents":5,"indexing":False,"fields":{"title":4}}
    assert e.calls==[("GET","/indexes/orders/stats")]
