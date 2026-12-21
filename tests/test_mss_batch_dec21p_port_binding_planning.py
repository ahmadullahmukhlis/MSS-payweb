from pyweb import config_port_values as m
import pytest

def test_port_spec_count():
    assert m.port_spec_count('80,100-102')==4

def test_port_spec_disjoint():
    assert m.port_spec_disjoint('80','81-82')

def test_port_spec_symmetric_difference():
    assert m.port_spec_symmetric_difference('80-82','82-84')==(80,81,83,84)

def test_port_service_reverse():
    assert m.port_service_reverse({'api':'80'})=={80:'api'}

def test_port_service_unassigned():
    assert m.port_service_unassigned(['a','b'],{'a':80})==('b',)

def test_port_service_outside_policy():
    assert m.port_service_outside_policy({'a':80,'b':443},'80')=={'b':443}

def test_port_free_inventory():
    assert m.port_free_inventory('80-82',used=[81])==(80,82)

def test_port_contiguous_allocation():
    assert m.port_contiguous_allocation('80-85',used=[81],count=3)==(82,83,84)

def test_port_fill_services():
    assert m.port_fill_services(['a','b'],{'a':81},'80-82')=={'a':81,'b':80}

def test_port_binding_report():
    assert not m.port_binding_report({'a':80,'b':80},'80')['valid']

def test_no_contiguous_space():
    with pytest.raises(ValueError): m.port_contiguous_allocation('80-82',used=[81],count=2)
