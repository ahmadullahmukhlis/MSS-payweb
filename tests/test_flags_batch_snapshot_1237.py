from unittest.mock import MagicMock
import pytest
from pyweb.advanced import Flags

def test_flag_snapshot():
    db=MagicMock()
    flags=Flags(db)
    assert flags.snapshot([])=={}
    with pytest.raises(ValueError):flags.snapshot(["a","a"])
    db.transaction.assert_not_called()
    session=db.transaction.return_value.__enter__.return_value
    session.execute.return_value.all.return_value=[("a",1),("b",0)]
    assert flags.snapshot(["b","a","c"])=={"b":False,"a":True,"c":False}
    session.execute.assert_called_once()
