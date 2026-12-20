import pytest
from pyweb import frontend_public_config_contract as m

def test_public_names():
    assert m.public_names(["PUBLIC_API"])==("PUBLIC_API",)

def test_missing_public_names():
    assert m.missing_public_names({},["PUBLIC_API"])==("PUBLIC_API",)

def test_public_values():
    assert m.public_values({"PUBLIC_X":1,"SECRET":"hidden"},allowed=["PUBLIC_X"])=={"PUBLIC_X":1}

def test_public_defaults():
    assert m.public_defaults({},{"PUBLIC_X":2},allowed=["PUBLIC_X"])=={"PUBLIC_X":2}

def test_typed_public_values():
    with pytest.raises(ValueError):
        m.typed_public_values({"PUBLIC_X":True},{"PUBLIC_X":int})

def test_public_config_digest():
    assert len(m.public_config_digest({"PUBLIC_X":1},allowed=["PUBLIC_X"]))==64

def test_public_config_etag():
    assert m.public_config_etag({"PUBLIC_X":1},allowed=["PUBLIC_X"]).startswith('"')

def test_public_config_size():
    assert m.public_config_size({"PUBLIC_X":1},allowed=["PUBLIC_X"])==14

def test_public_config_changes():
    assert m.public_config_changes({"PUBLIC_X":1},{"PUBLIC_X":2},allowed=["PUBLIC_X"])==("PUBLIC_X",)

def test_public_config_response():
    assert m.public_config_response({"PUBLIC_X":1},allowed=["PUBLIC_X"]).headers["cache-control"]=="no-store"
