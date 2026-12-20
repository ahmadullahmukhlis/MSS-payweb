import pytest
from pyweb.storage_content_disposition_safe import attachment_disposition,content_disposition
def test_contract_1():
    assert attachment_disposition('a.pdf').startswith('attachment;')

def test_contract_2():
    assert content_disposition('a.pdf',inline=True).startswith('inline;')

def test_contract_3():
    assert 'filename="a_b.pdf"' in attachment_disposition('a b.pdf')

def test_contract_4():
    assert '%C3%A9' in attachment_disposition('é.pdf')

def test_contract_5():
    assert '%22' in attachment_disposition('a"b')

def test_contract_6():
    with pytest.raises(ValueError):content_disposition('a',inline=1)

def test_contract_7():
    with pytest.raises(ValueError):attachment_disposition('   ')

def test_contract_8():
    with pytest.raises(ValueError):attachment_disposition('a/b')

def test_contract_9():
    with pytest.raises(ValueError):attachment_disposition('a'+chr(10))

def test_contract_10():
    with pytest.raises(ValueError):attachment_disposition('..')
