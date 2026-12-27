import pytest
from fastapi import HTTPException
from pyweb.jetstream import ActiveTeams

def test_invalid_auth():
    with pytest.raises(TypeError):ActiveTeams(None).require(None)

def test_invalid_roles():
    with pytest.raises(ValueError):ActiveTeams(None).require(lambda:None,[])

@pytest.mark.parametrize("user",[None,{},{"id":True},{"id":0}])
def test_invalid_principal(user):
    guard=ActiveTeams(None).require(lambda:None)
    with pytest.raises(HTTPException) as exc:guard(user)
    assert exc.value.status_code==401
