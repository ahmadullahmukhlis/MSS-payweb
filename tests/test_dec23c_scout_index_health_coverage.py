from pyweb.scout_health import *
from pyweb.scout import MeiliEngine
class Engine(MeiliEngine):
    def __init__(self,index="items"):
        self.index=index;self.fields={"id","name"}
    def _call(self,*a,**kw):
        return {"numberOfDocuments":10,"isIndexing":False,"fieldDistribution":{"id":10,"name":8,"private":10}}
def allow(*a): return True
def report(): return index_health(Engine(),"user",allow)

def test_index_health_validate():
    assert index_health_validate(report())["documents"]==10

def test_index_field_coverage():
    assert index_field_coverage(report())["name"]==.8

def test_index_missing_fields():
    assert index_missing_fields(report(),["missing"])==("missing",)

def test_index_low_coverage():
    assert index_low_coverage(report(),{"name":.9})==("name",)

def test_index_readiness():
    assert index_readiness(report(),required=["id"])["ready"]

def test_require_index_ready():
    assert require_index_ready(report())["ready"]

def test_index_health_changes():
    assert index_health_changes(report(),report())["document_delta"]==0

def test_index_health_batch():
    assert len(index_health_batch([Engine("a"),Engine("b")],"u",allow))==2

def test_index_health_summary():
    assert index_health_summary({"items":report()})["documents"]==10

def test_index_health_gate():
    assert index_health_gate([Engine()],"u",allow)["items"]["ready"]
