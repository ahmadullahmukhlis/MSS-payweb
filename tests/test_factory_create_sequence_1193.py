from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from pyweb.advanced import Factory

def test_create_sequence_flushes_once():
    session=Mock()
    factory=Factory(SimpleNamespace,lambda:{"active":True})
    with pytest.raises(TypeError):factory.create_sequence(session,[None])
    session.add_all.assert_not_called()
    result=factory.create_sequence(session,[{"name":"A"},{"name":"B"}])
    assert [item.name for item in result]==["A","B"]
    session.add_all.assert_called_once_with(result)
    session.flush.assert_called_once()
    session.commit.assert_not_called()
