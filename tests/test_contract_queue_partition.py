from pyweb.contract_queue_partition import *
from datetime import date

def test_contract_1():
    assert partition_for('a',1)==0

def test_contract_2():
    assert partition_jobs(['a','b'],1)==(('a','b'),)

def test_contract_3():
    assert sum(partition_loads(['a','b'],3))==2

def test_contract_4():
    assert busiest_partition([],3)==0

def test_contract_5():
    assert same_partition('a','a',7)
