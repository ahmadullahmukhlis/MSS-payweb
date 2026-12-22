from pyweb import storage_directory_usage_budget as m
import pytest
u={'files':2,'bytes':20,'truncated':False}

def test_quota_operation():
    assert m.quota_operation(u,{'kind':'add','size':5})['bytes']==25

def test_quota_operation_plan():
    assert m.quota_operation_plan(u,[{'kind':'delete','size':5}])[-1]['files']==1

def test_quota_operation_peaks():
    assert m.quota_operation_peaks(u,[{'kind':'add','size':5}])=={'bytes':25,'files':3}

def test_quota_require_operations():
    assert m.quota_require_operations(u,[{'kind':'add','size':5}],max_bytes=30,max_files=3)['bytes']==25

def test_quota_operation_report():
    assert m.quota_operation_report(u,[],max_bytes=30,max_files=3)['final']['within_quota']

def test_quota_available_batch_prefix():
    assert m.quota_available_batch_prefix(u,[3,4],max_bytes=24,max_files=4)==1

def test_quota_replacement_admission():
    assert m.quota_replacement_admission(u,5,10,max_bytes=30,max_files=2)['within_quota']

def test_quota_overage():
    assert m.quota_overage(u,max_bytes=10,max_files=1)=={'bytes':10,'files':1}

def test_quota_require_fleet():
    assert m.quota_require_fleet({'a':u},{'a':{'max_bytes':30,'max_files':3}})['a']['within_quota']

def test_quota_capacity_for():
    assert m.quota_capacity_for(u,3,max_bytes=30,max_files=9)==3

def test_peak_rejected():
    with pytest.raises(ValueError): m.quota_require_operations(u,[{'kind':'add','size':20},{'kind':'delete','size':20}],max_bytes=30,max_files=3)
