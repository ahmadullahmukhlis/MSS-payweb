import pytest
from pyweb.deployment_environment_variable_contract import verify_environment
def test_contract():
    assert verify_environment({"APP_KEY":"private"},["APP_KEY"])
    with pytest.raises(RuntimeError) as exc:verify_environment({"APP_KEY":"private"},["APP_KEY","DATABASE_URL"])
    assert "DATABASE_URL" in str(exc.value) and "private" not in str(exc.value)
    with pytest.raises(RuntimeError):verify_environment({"APP_KEY":" "},["APP_KEY"])
