import pytest
from pyweb.pennant import Feature,Features

def test_feature_catalog_requires_mapping():
    with pytest.raises(TypeError):
        Features(None,[("launch",Feature(0)),("launch",Feature(10000))])
    features=Features(None,{"launch":Feature(500)})
    assert features.catalog()=={"launch":{"basis_points":500}}
