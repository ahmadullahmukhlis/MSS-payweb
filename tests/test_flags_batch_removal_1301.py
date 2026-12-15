from unittest.mock import MagicMock
import pytest
from pyweb.advanced import Flags

def test_batch_flag_removal():
    db=MagicMock()
    flags=Flags(db)
    assert flags.forget_many([])==0
    with pytest.raises(ValueError):flags.forget_many(["a","a"])
    db.transaction.assert_not_called()
    session=db.transaction.return_value.__enter__.return_value
    session.execute.return_value.rowcount=2
    assert flags.forget_many(["a","b"])==2
    assert ["a","b"] in session.execute.call_args.args[0].compile().params.values()
