import pytest
from pyweb import passport_machine_admin as m
class Admin:
    def _permit(self,actor,client,action):
        if actor!='operator':raise PermissionError()

def test_machine_client_selection():
    with pytest.raises(ValueError):m.machine_client_selection(['a','a'])

def test_machine_admin_time():
    assert m.machine_admin_time(10)==10

def test_machine_authorize_selection():
    with pytest.raises(PermissionError):m.machine_authorize_selection(Admin(),'other',['a'],'inventory')

def test_machine_expiry_inventory():
    assert m.machine_expiry_inventory(Admin(),'operator',[])=={}

def test_machine_expiry_totals():
    assert m.machine_expiry_totals({'x':{'total':2,'active':1,'expired':1}})['expired']==1

def test_machine_expiry_report():
    assert m.machine_expiry_report(Admin(),'operator',[])['totals']['total']==0

def test_machine_prune_expired():
    assert m.machine_prune_expired(Admin(),'operator',[])=={'removed':0,'more':False}

def test_machine_prune_batches():
    assert m.machine_prune_batches(Admin(),'operator',[])['removed']==0

def test_machine_prune_preview():
    assert m.machine_prune_preview(Admin(),'operator',[])==0

def test_machine_prune_require_complete():
    with pytest.raises(RuntimeError):m.machine_prune_require_complete({'more':True})
