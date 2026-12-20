import pytest
from pyweb.header_vary import merge_vary
def test_vary():
    assert merge_vary('Accept','accept')=='Accept'
    assert merge_vary('','Origin')=='Origin'
    assert merge_vary('Accept','*')=='*'
    assert merge_vary('Accept, Origin','Encoding')=='Accept, Origin, Encoding'
    with pytest.raises(ValueError): merge_vary('','Bad Name')
