import pytest
from pyweb.core import Router

@pytest.mark.parametrize("destination",["/\\evil.example","/%5cevil.example","/a\\b"])
def test_redirect_rejects_backslashes(destination):
    router=Router()
    with pytest.raises(ValueError):router.redirect("/old",destination)
    assert not router.routes

def test_valid_local_redirect():
    router=Router()
    router.redirect("/old","/new")
    assert len(router.routes)==1
