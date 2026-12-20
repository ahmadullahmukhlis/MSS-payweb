import pytest
from enum import Enum
from pyweb.config_enum_values import enum_value
class Mode(Enum):
    DEV="dev"
    PROD="prod"
def test_enum():
    assert enum_value(Mode,"dev")==Mode.DEV
    assert enum_value(Mode,Mode.PROD)==Mode.PROD
    assert enum_value(Mode,"DEV",case_sensitive=False)==Mode.DEV
    with pytest.raises(ValueError): enum_value(Mode,"DEV")
    with pytest.raises(TypeError): enum_value(str,"dev")
