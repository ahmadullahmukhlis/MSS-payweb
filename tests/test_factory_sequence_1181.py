from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from pyweb.advanced import Factory

def test_factory_sequence():
    defaults=Mock(return_value={"active":True})
    factory=Factory(SimpleNamespace,defaults)
    with pytest.raises(TypeError):factory.make_sequence([{"name":"A"},None])
    defaults.assert_not_called()
    items=factory.make_sequence([{"name":"A"},{"name":"B","active":False}])
    assert [(v.name,v.active) for v in items]==[("A",True),("B",False)]
    assert defaults.call_count==2
