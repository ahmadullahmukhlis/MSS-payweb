import pytest
from pyweb import header_vary as v

def test_vary_require():
    assert v.vary_require('Accept',['accept'])=='Accept'

def test_vary_canonical():
    assert v.vary_canonical('B, a, A')=='a, b'

def test_vary_count():
    assert v.vary_count('Accept, accept')==1

def test_vary_difference():
    assert v.vary_difference('Accept','Accept-Encoding')['added']==('accept-encoding',)

def test_vary_cacheable():
    assert not v.vary_cacheable('*')

def test_vary_key_digest():
    assert v.vary_key_digest('Accept',{'Accept':'a'})==v.vary_key_digest('accept',{'accept':'a'})

def test_vary_match_report():
    assert v.vary_match_report('Accept',{'Accept':'a'},{'Accept':'b'})['changed']==('accept',)

def test_vary_select_variant():
    assert v.vary_select_variant('Accept',[{'Accept':'a'},{'Accept':'b'}],{'Accept':'b'})==1

def test_vary_merge_many():
    assert v.vary_equal(v.vary_merge_many(['Accept','Encoding']),'accept,encoding')

def test_vary_require_cacheable():
    assert v.vary_require_cacheable('Accept')=='accept'
