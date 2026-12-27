import pytest
from pyweb.feature_rollout import FeatureRollout

@pytest.mark.parametrize("subjects", [["a","a"],"abc",["a"]*501])
def test_invalid_subject_inventory(subjects):
    with pytest.raises(ValueError):
        FeatureRollout(None).evaluate_many("flag",subjects,basis_points=100,eligible=False)
