from unittest.mock import Mock
from fastapi import Response
import pytest
from pyweb.security import Sessions,digest

def test_rotation_fences_previous_token_to_account():
    s=Mock()
    Sessions(None).create(s,7,Response(),previous="old")
    stmt=s.execute.call_args.args[0]
    assert set(stmt.compile().params.values())=={digest("old"),7}
    assert "user_id" in str(stmt)
    with pytest.raises(ValueError):Sessions(None).create(s,True,Response())
