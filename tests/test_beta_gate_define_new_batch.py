import pytest
from pyweb.services import Gate

def test_define_new_many():
    gate = Gate()
    gate.define("existing", lambda user: False)
    with pytest.raises(ValueError):
        gate.define_new_many({"new": lambda user: True, "existing": lambda user: True})
    assert not gate.defined("new")
    assert not gate.allows("existing", None)
    assert gate.define_new_many({"new": lambda user: True}) is gate
    assert gate.allows("new", None)
