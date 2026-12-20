import pytest
from pyweb.config_layer_provenance import resolve_layers
def test_layers():
    assert resolve_layers([])==({}, {})
    assert resolve_layers([("default",{"port":80})])==({"port":80},{"port":"default"})
    assert resolve_layers([("default",{"port":80}),("env",{"port":443})])==({"port":443},{"port":"env"})
    assert resolve_layers([("env",{"enabled":False})])[0]["enabled"] is False
    with pytest.raises(ValueError): resolve_layers([("env",{1:"bad"})])
