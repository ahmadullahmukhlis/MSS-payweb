from pyweb import deployment_service_provider_contract as m
from threading import RLock
import pytest
class C:
    _lock=RLock()
    def __init__(self,rows): self.rows=rows
    def bound(self,k): return k in self.rows
    def lifetime(self,k): return self.rows[k]
c=C({'db':'singleton','cache':'scoped'})
contract={'db':['singleton'],'cache':['scoped'],'queue':['singleton']}

def test_binding_required_keys():
    assert m.binding_required_keys(contract)==('db','cache','queue')

def test_binding_allowed_lifetimes():
    assert m.binding_allowed_lifetimes(contract,'db')==('singleton',)

def test_binding_missing_keys():
    assert m.binding_missing_keys(c,contract)==('queue',)

def test_binding_mismatched_keys():
    assert m.binding_mismatched_keys(c,{'cache':['singleton']})==('cache',)

def test_binding_ready_keys():
    assert m.binding_ready_keys(c,contract)==('db','cache')

def test_binding_coverage():
    assert m.binding_coverage(c,contract).numerator==2

def test_binding_contract_diff():
    assert m.binding_contract_diff(contract,{'db':['singleton']})['removed']==('cache','queue')

def test_binding_contract_digest():
    assert len(m.binding_contract_digest(contract))==64

def test_binding_fleet_failures():
    assert m.binding_fleet_failures({'local':c},contract)==('local',)

def test_require_binding_fleet():
    assert m.require_binding_fleet({'local':c},{'db':['singleton']})['ready']
