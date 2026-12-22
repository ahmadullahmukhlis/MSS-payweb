from pyweb import config_layer_provenance as m
import pytest
layers=[('defaults',{'port':80,'mode':'dev'}),('env',{'port':443})]

def test_layer_inventory():
    assert m.layer_inventory(layers)==tuple(layers)

def test_layer_validate_order():
    assert m.layer_validate_order(layers,['defaults','env'])==tuple(layers)

def test_layer_required_keys_by_source():
    assert m.layer_required_keys_by_source(layers,{'port':['defaults','env']})==()

def test_layer_require_history():
    assert m.layer_require_history(layers,{'port':['defaults','env']})[0]['port']==443

def test_layer_override_budget():
    assert m.layer_override_budget(layers,maximum=1)=={'port':('defaults','env')}

def test_layer_source_document():
    assert m.layer_source_document(layers)['sources']['port']=='env'

def test_layer_provenance_digest():
    assert len(m.layer_provenance_digest(layers))==64

def test_layer_require_digest():
    assert m.layer_require_digest(layers,m.layer_provenance_digest(layers))[0]['port']==443

def test_layer_release_report():
    assert m.layer_release_report(layers,required={'port':['env']})['ready']

def test_layer_release_gate():
    assert m.layer_release_gate(layers,required={'port':['env']})[0]['port']==443

def test_protected_override():
    with pytest.raises(ValueError): m.layer_release_gate(layers,required={},protected=['port'])
