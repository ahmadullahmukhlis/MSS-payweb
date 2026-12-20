from itertools import repeat
import pytest
from pyweb.validation import Validator

def test_schema_budget():
    assert Validator({"name":"required|string"}).passes({"name":"Ada"})
    with pytest.raises(ValueError):Validator({"name":repeat("string")})
