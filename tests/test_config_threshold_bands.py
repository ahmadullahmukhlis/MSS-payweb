import pytest
from pyweb.config_threshold_bands import ThresholdBands
def t(): return ThresholdBands([10,20],["low","mid","high"])
def test_index(): assert t().index(10)==1
def test_classify(): assert t().classify(20)=="high"
def test_labels(): assert t().labels()==("low","mid","high")
def test_thresholds(): assert t().thresholds()==(10,20)
def test_bounds(): assert t().bounds("low")== (None,10)
def test_many(): assert t().classify_many([1,10,20])==("low","mid","high")
def test_histogram(): assert t().histogram([1,2,20])=={"low":2,"mid":0,"high":1}
def test_same(): assert t().same_band(11,19)
def test_crossing(): assert t().crossing(21,1)==-2
def test_inventory():
    assert t().inventory()["high"]==(20,None)
    with pytest.raises(ValueError): ThresholdBands([10,10],["a","b","c"])
