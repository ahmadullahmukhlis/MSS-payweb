import pytest
from pyweb.pennant import Feature,Features

def test_feature_catalog_is_independent_and_immutable():
    definitions={"launch":Feature(1000)}
    features=Features(None,definitions)
    definitions["other"]=Feature()
    assert list(features.definitions)==["launch"]
    with pytest.raises(TypeError):features.definitions["other"]=Feature()
    assert features.definitions["launch"].basis_points==1000
