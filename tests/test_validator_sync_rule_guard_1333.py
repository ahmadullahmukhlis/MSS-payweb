import pytest
from pyweb.validation import Validator,Rule

def test_async_rule_cannot_bypass_validation():
    async def check(value,data):return False
    validator=Validator({"name":[Rule(check,"Denied")]})
    with pytest.raises(TypeError,match="synchronous"):validator.validate({"name":"example"})
