import pytest
from pyweb.request_input import RequestInput
@pytest.fixture
def i(): return RequestInput({"id":7,"code":"USD","country":"AF","slug":"order-one","rate":250,"status":201,"digest":"a"*64,"time":"UTC","a":None,"b":"x","record":{"x":1}})

def test_currency_code(i):
    assert i.currency_code("code")=="USD"

def test_country_code(i):
    assert i.country_code("country")=="AF"

def test_http_status(i):
    assert i.http_status("status")==201

def test_port(i):
    assert i.port("status")==201

def test_slug(i):
    assert i.slug("slug")=="order-one"

def test_sha256_digest(i):
    assert i.sha256_digest("digest")=="a"*64

def test_timezone(i):
    assert i.timezone("time").key=="UTC"

def test_basis_points(i):
    assert i.basis_points("rate")==250

def test_non_null_fields(i):
    assert i.non_null_fields("id","b")=={"id":7,"b":"x"}

def test_without_nulls(i):
    assert not i.without_nulls().has("a")
