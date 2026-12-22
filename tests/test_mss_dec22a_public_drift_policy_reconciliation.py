from pyweb import config_public_drift_report as m
import pytest
a=m.ConfigDrift(('name',),('debug',),())
b=m.ConfigDrift(('debug',),('name',),('debug',))

def test_drift_inventory():
    assert m.drift_inventory({'a':a})=={'a':a}

def test_drift_critical_inventory():
    assert m.drift_critical_inventory({'a':a,'b':b})=={'b':('debug',)}

def test_drift_changed_inventory():
    assert m.drift_changed_inventory({'a':a})=={'a':('name',)}

def test_drift_require_budget():
    assert m.drift_require_budget({'a':a},maximum_changed=1)=={'a':a}

def test_drift_inventory_digest():
    assert len(m.drift_inventory_digest({'a':a}))==64

def test_drift_inventory_require_digest():
    assert m.drift_inventory_require_digest({'a':a},m.drift_inventory_digest({'a':a}))=={'a':a}

def test_drift_inventory_transitions():
    assert m.drift_inventory_transitions({'a':a},{'a':b})['regressed']==('a',)

def test_drift_require_quorum():
    assert m.drift_require_quorum({'a':a,'b':b},1)==('a',)

def test_drift_inventory_summary():
    assert m.drift_inventory_summary({'a':a,'b':b})['ready']==1

def test_drift_inventory_documents():
    assert m.drift_inventory_documents({'a':a})['a']['changed']==['name']

def test_critical_denied():
    with pytest.raises(RuntimeError): m.drift_require_budget({'b':b},maximum_changed=10)
