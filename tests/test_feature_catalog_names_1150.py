from unittest.mock import Mock
from pyweb.pennant import Features,Feature

def test_catalog_metadata_has_no_eligibility_side_effects():
    eligible=Mock(return_value=True)
    features=Features(None,{"launch":Feature(1000,eligible)})
    result=features.catalog()
    assert result=={"launch":{"basis_points":1000}}
    result["launch"]["basis_points"]=0
    assert features.catalog()["launch"]["basis_points"]==1000
    eligible.assert_not_called()
