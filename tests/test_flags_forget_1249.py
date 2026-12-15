from unittest.mock import MagicMock
import pytest
from pyweb.advanced import Flags

def test_flag_forget_targets_one_name():
    db=MagicMock()
    flags=Flags(db)
    with pytest.raises(ValueError):flags.forget("")
    db.transaction.assert_not_called()
    session=db.transaction.return_value.__enter__.return_value
    session.execute.return_value.rowcount=1
    assert flags.forget("checkout")
    assert "checkout" in session.execute.call_args.args[0].compile().params.values()
    session.execute.return_value.rowcount=0
    assert not flags.forget("checkout")
