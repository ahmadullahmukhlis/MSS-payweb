from unittest.mock import Mock
import pytest
from pyweb.advanced import Factory

def test_factory_defaults_are_validated_before_construction():
    model=Mock()
    async def defaults():return {"name":"A"}
    for callback in (defaults,lambda:[],lambda:{1:"A"}):
        with pytest.raises(TypeError):Factory(model,callback).make()
    model.assert_not_called()
    Factory(model,lambda:{"name":"A"}).make(name="B")
    model.assert_called_once_with(name="B")
