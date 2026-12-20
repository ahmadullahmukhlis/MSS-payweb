import pytest
from pyweb.http_basic_challenge import basic_challenge,basic_unauthorized

def test_unauthorized_response():
    response=basic_unauthorized("Admin")
    assert response.status_code==401
    assert response.headers["www-authenticate"]=='Basic realm="Admin", charset="UTF-8"'
    assert response.headers["cache-control"]=="no-store"
    with pytest.raises(ValueError):basic_challenge("Admin",utf8=1)
