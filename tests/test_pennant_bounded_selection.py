from itertools import repeat
from unittest.mock import Mock
import pytest
from pyweb.pennant import Features

def test_unbounded_iterator_is_rejected():
    f=object.__new__(Features);f.definitions={};f.db=Mock()
    with pytest.raises(ValueError,match="Invalid feature selection"):
        f.snapshot("user",1,names=repeat("x"))
    f.db.transaction.assert_not_called()

def test_invalid_name_type():
    f=object.__new__(Features);f.definitions={}
    with pytest.raises(ValueError):
        f.snapshot("user",1,names=[[]])
