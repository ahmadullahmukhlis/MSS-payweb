from pyweb.contract_http_accept import *

def test_contract_1():
    assert media_preferences('text/html') == ('text/html',)

def test_contract_2():
    assert media_preferences('text/html;q=0.2,application/json') == ('application/json','text/html')

def test_contract_3():
    assert media_preferences('text/html;q=0,application/json') == ('application/json',)

def test_contract_4():
    assert media_preferences('TEXT/HTML') == ('text/html',)

def test_contract_5():
    assert media_preferences('text/html,application/json') == ('text/html','application/json')
