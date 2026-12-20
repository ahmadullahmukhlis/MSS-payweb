from enum import Enum
import pytest
from pyweb.config_enum_values import enum_name
class Mode(Enum):
    FAST=1
    SLOW=2

def test_enum_names():
    assert enum_name(Mode,"fast",case_sensitive=False) is Mode.FAST
    with pytest.raises(ValueError):enum_name(Mode,"fast")
