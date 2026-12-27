from unittest.mock import Mock
import pytest
from pyweb import recovery

def test_generation_failure_preserves_existing_codes(monkeypatch):
    monkeypatch.setattr(recovery.secrets,"token_hex",lambda n:"a"*32)
    session=Mock()
    with pytest.raises(RuntimeError):recovery.RecoveryCodes.replace(session,1,2)
    session.execute.assert_not_called()
    session.add_all.assert_not_called()
