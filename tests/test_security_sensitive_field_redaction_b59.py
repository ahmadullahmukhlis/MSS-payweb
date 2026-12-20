import pytest
from itertools import repeat
from pyweb.security_sensitive_field_redaction import redact

def test_contract_1():
    assert redact({'Password':'x','safe':1})=={'Password':'[REDACTED]','safe':1}

def test_contract_2():
    assert redact({'a':[{'token':'x'}]})=={'a':[{'token':'[REDACTED]'}]}

def test_contract_3():
    assert redact({'private':'x'},fields=['private'])=={'private':'[REDACTED]'}

def test_contract_4():
    assert redact({'a':1},max_depth=1)=={'a':'[TRUNCATED]'}

def test_contract_5():
    assert redact([1,2],max_nodes=3)==[1,2]

def test_contract_6():
    with pytest.raises(ValueError):redact([1,2],max_nodes=2)

def test_contract_7():
    with pytest.raises(ValueError):redact({'secret':'x'},max_nodes=1)

def test_contract_8():
    with pytest.raises(ValueError):redact({1:'a','1':'b'})

def test_contract_9():
    with pytest.raises(ValueError):redact({},fields=repeat('x'))

def test_contract_10():
    with pytest.raises(ValueError):redact({},max_nodes=True)
