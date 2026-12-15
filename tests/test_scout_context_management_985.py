from unittest.mock import Mock
import pytest
from pyweb.scout import MeiliEngine

def test_context_closes_transport_on_exception():
    engine=object.__new__(MeiliEngine)
    engine.transport=Mock()
    with pytest.raises(RuntimeError):
        with engine as active:
            assert active is engine
            raise RuntimeError("operation failed")
    engine.transport.close.assert_called_once_with()
