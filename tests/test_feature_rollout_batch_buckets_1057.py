import pytest
from pyweb.feature_rollout import FeatureRollout

def test_bulk_buckets_equal_single_subject_results():
    rollout=FeatureRollout(None,namespace="project")
    subjects=["user-b","user-a"]
    result=rollout.buckets("feature",subjects)
    assert list(result)==subjects
    assert result=={s:rollout.bucket("feature",s) for s in subjects}
    assert all(0<=v<10000 for v in result.values())
    with pytest.raises(ValueError):rollout.buckets("feature",["a","a"])
    with pytest.raises(ValueError):rollout.buckets("feature",[""])
