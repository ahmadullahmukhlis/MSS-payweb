from pyweb.contract_http_link_relations import *

def test_contract_1():
    assert parse_relation('</p>; rel="next NEXT"')==('/p',('next',))

def test_contract_2():
    assert relation_targets(['</p>; rel="next"'],'next')==('/p',)

def test_contract_3():
    assert relation_names(['</p>; rel="next prev"'])==('next','prev')

def test_contract_4():
    assert not has_relation(['</p>; rel="next"'],'prev')

def test_contract_5():
    assert unique_relation_target(['</p>; rel="next"'],'next')=='/p'
