from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from pyweb.advanced import Factory

def test_factory_defaults_are_evaluated_for_each_item():
    defaults=Mock(side_effect=[{"n":1},{"n":2}])
    f=Factory(SimpleNamespace,defaults)
    session=Mock()
    result=f.create_many(session,2,kind="sample")
    assert [(r.n,r.kind) for r in result]==[(1,"sample"),(2,"sample")]
    session.add_all.assert_called_once_with(result)
    session.flush.assert_called_once()
    with pytest.raises(ValueError):f.make_many(True)
