import pytest
from unittest.mock import Mock
from pyweb.query_extensions import reorder

def test_reorder_rejects_nonboolean_direction():
    query=Mock()
    for direction in ("false",1,None):
        with pytest.raises(ValueError):reorder(query,"id",descending=direction)
    assert query.mock_calls==[]
