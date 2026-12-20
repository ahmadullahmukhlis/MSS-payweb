from pyweb.contract_cache_hit_report import *
from datetime import date

def test_contract_1():
    assert cache_requests(3,7)==10

def test_contract_2():
    assert hit_ratio(3,1)==.75

def test_contract_3():
    assert miss_ratio(3,1)==.25

def test_contract_4():
    assert hit_target_met(9,1,90)

def test_contract_5():
    assert cache_report(3,1)=={'requests':4,'hit_ratio':.75,'miss_ratio':.25}
