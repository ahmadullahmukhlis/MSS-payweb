from pyweb.contract_locale_negotiation import *

def test_contract_1():
    assert negotiate_locale(['fr'],['en','fr'],'en') == 'fr'

def test_contract_2():
    assert negotiate_locale(['fr-CA'],['en','fr'],'en') == 'fr'

def test_contract_3():
    assert negotiate_locale(['FR_ca'],['en','fr-ca'],'en') == 'fr-ca'

def test_contract_4():
    assert negotiate_locale(['de','fr'],['en','fr'],'en') == 'fr'

def test_contract_5():
    assert negotiate_locale([],['en'],'en') == 'en'
