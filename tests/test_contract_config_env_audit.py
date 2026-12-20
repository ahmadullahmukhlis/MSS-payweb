from pyweb.contract_config_env_audit import *

def test_contract_1():
    assert missing_variables(['A','B'],{'A':'x'})==('B',)

def test_contract_2():
    assert blank_variables(['A','B'],{'A':' ','B':'x'})==('A',)

def test_contract_3():
    assert present_variables(['A','B'],{'B':'x'})==('B',)

def test_contract_4():
    assert unexpected_variables(['A'],{'A':'x','B':'y'})==('B',)

def test_contract_5():
    assert environment_complete(['A'],{'A':'x'})
