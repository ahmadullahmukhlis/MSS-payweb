import pytest
from pyweb.deployment_trusted_cors_origin_contract import validate_origins
def test_origins():
    assert validate_origins(["https://app.example.org"]*2)==("https://app.example.org",)
    assert validate_origins(["http://localhost:3000"],allow_localhost=True)==("http://localhost:3000",)
    for origin in ("*","http://app.example.org","https://user@app.example.org","https://app.example.org/path"):
        with pytest.raises(ValueError):validate_origins([origin])
