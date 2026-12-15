import pytest
from pyweb.scout import MeiliEngine

@pytest.mark.parametrize("fields",["id",{"id":1},["id","id"],["id",1]])
def test_invalid_fields(fields):
    with pytest.raises(ValueError):
        MeiliEngine("https://example.com","token","records",fields=fields)

def test_explicit_catalog():
    with __import__("httpx").Client() as client:
        engine=MeiliEngine("https://example.com","token","records",fields=["id","name"],client=client)
        assert engine.fields=={"id","name"}
