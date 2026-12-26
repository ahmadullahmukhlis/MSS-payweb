import pytest
from pydantic import ValidationError
from pyweb.passport_connections import DisconnectInput,connections_router

def test_invalid_selection():
    assert DisconnectInput(clients=["client_a"]).clients==["client_a"]
    for clients in (["a","a"],["a/b"],[""],["x"*129]):
        with pytest.raises(ValidationError):DisconnectInput(clients=clients)
    with pytest.raises(TypeError):connections_router(None,None,lambda *args:True)
