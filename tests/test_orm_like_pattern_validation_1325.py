from unittest.mock import Mock
import pytest
from pyweb.query_extensions import where_like

def test_like_rejects_invalid_options_before_access():
    query=Mock()
    for pattern,flag in [(None,False),("a",1),("a","false")]:
        with pytest.raises(ValueError):where_like(query,"name",pattern,insensitive=flag)
    assert query.mock_calls==[]
