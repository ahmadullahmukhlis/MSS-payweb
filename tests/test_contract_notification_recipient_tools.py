from pyweb.contract_notification_recipient_tools import *

def test_contract_1():
    assert unique_recipients(['a','b','a'])==('a','b')

def test_contract_2():
    assert exclude_recipients(['a','b'],['a'])==('b',)

def test_contract_3():
    assert intersect_recipients(['a','b'],['b'])==('b',)

def test_contract_4():
    assert recipient_batches(['a','b','c'],2)==(('a','b'),('c',))

def test_contract_5():
    assert duplicate_recipients(['a','b','a','a'])==('a',)
