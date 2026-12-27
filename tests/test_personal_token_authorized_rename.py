import pytest
from pyweb.personal_tokens import PersonalTokens
def test_rename_validation():
    s=PersonalTokens(None,["read"],lambda *a:False)
    with pytest.raises(ValueError):s.rename({"id":1},"a"*32," ")
    with pytest.raises(ValueError):s.rename({"id":1},"bad","name")
    with pytest.raises(PermissionError):s.rename({"id":1},"a"*32,"name")
