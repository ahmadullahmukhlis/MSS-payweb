from pyweb.contract_queue_failure_inventory import *

def test_contract_1():
    assert failure_counts(['a','a','b'])=={'a':2,'b':1}

def test_contract_2():
    assert most_common_failure(['b','a'])=='a'

def test_contract_3():
    assert failure_categories(['b','a'])==('a','b')

def test_contract_4():
    assert category_fraction(['a','b'],'a')==.5

def test_contract_5():
    assert repeated_failures(['a','b','a'])==('a',)
