import pytest
from pyweb.feature_rollout import FeatureRollout

def test_no_db_for_ineligible():
    rollout=FeatureRollout(None)
    rows=rollout.evaluate_many("flag",["a","b"],basis_points=10000,eligible=False)
    assert all(not r["enabled"] for r in rows.values())

def test_empty_invalid_policy():
    with pytest.raises(ValueError):
        FeatureRollout(None).evaluate_many("flag",[],basis_points=-1)

def test_duplicate_rates():
    with pytest.raises(ValueError):
        FeatureRollout(None).cohort_at_rates("flag",["a"],[100,100])

def test_cohort_change():
    assert FeatureRollout(None).cohort_change("flag",["a","b"],0,10000)=={"added":("a","b"),"removed":()}
