import pytest
from pyweb.collection_weighted_statistics import weighted_distribution_distance

def test_shift():
    report=weighted_distribution_distance([0,2],[1,1],[2,4],[1,1])
    assert report["wasserstein"]==pytest.approx(2)
    assert report["ks"]==pytest.approx(.5)

def test_same_distribution_and_zero_weights():
    assert weighted_distribution_distance([0,1,99],[1,1,0],[1,0],[2,2])=={"wasserstein":0.0,"ks":0.0}

def test_invalid():
    with pytest.raises(ValueError):
        weighted_distribution_distance([1],[0],[1],[1])
