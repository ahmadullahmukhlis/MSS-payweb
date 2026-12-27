import pytest
from pyweb.personal_tokens import PersonalTokens
def test_selection():
    s=PersonalTokens(None,["read"],lambda *a:False)
    with pytest.raises(ValueError):s.selected_status({"id":1},[])
    with pytest.raises(ValueError):s.selected_status({"id":1},["a"*32]*2)
    with pytest.raises(PermissionError):s.selected_status({"id":1},["a"*32])
