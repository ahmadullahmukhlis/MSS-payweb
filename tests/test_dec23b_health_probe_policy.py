from pyweb.deployment_health_probes import *
OK={"status":"ok","checks":{"database":"ok"}}
BAD={"status":"unavailable","checks":{"database":"unavailable"}}
import json
class Fake:
    def get(self,path,**kwargs):
        return type("Response",(),{"headers":{"cache-control":"no-store","content-type":"application/json"},"content":json.dumps(OK).encode(),"status_code":200})()
def test_health_check_names():
    assert health_check_names(OK)==("database",)

def test_health_check_state():
    assert health_check_state(BAD,"database")=="unavailable"

def test_health_require_checks():
    assert health_require_checks(OK,["database"])

def test_health_select_checks():
    assert health_select_checks(OK,["database"])==OK

def test_health_sample_summary():
    assert health_sample_summary([OK,BAD])=={"count":2,"ready":1,"unavailable":1}

def test_health_sample_ratio():
    assert health_sample_ratio([OK,BAD])==0.5

def test_health_sample_require():
    assert health_sample_require([OK])["ready"]==1

def test_health_collect():
    assert len(health_collect(Fake(),count=2))==2

def test_health_dependency_failures():
    assert health_dependency_failures([OK,BAD,BAD])=={"database":2}

def test_health_probe_report():
    assert health_probe_report(Fake(),count=2)["ready"]==2
