import pytest
from pyweb.feature_rollout import FeatureRollout

@pytest.mark.parametrize("namespace",["bad\x00name","bad\ud800"])
def test_invalid_namespace(namespace):
    with pytest.raises(ValueError,match="Invalid rollout namespace"):
        FeatureRollout(None,namespace=namespace)

def test_valid_namespace_is_deterministic():
    rollout=FeatureRollout(None,namespace="افغانستان")
    assert 0<=rollout.bucket("flag","user")<10000
    assert rollout.bucket("flag","user")==rollout.bucket("flag","user")
