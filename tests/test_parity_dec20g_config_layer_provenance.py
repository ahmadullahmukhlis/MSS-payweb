import pytest
from pyweb.config_layer_provenance import resolve_layers,layer_history

def test_layer_history():
    rows=[("base",{"debug":False}),("environment",{"debug":True})]
    assert resolve_layers(rows)==({"debug":True},{"debug":"environment"})
    assert layer_history(rows)=={"debug":("base","environment")}
    with pytest.raises(ValueError):resolve_layers([("base",{}),("base",{})])
