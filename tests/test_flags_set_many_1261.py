from unittest.mock import MagicMock
import pytest
from pyweb.advanced import Flags

def test_flag_batch_preflight():
    db=MagicMock()
    flags=Flags(db)
    with pytest.raises(ValueError):flags.set_many({"a":True,"b":"false"})
    assert flags.set_many({})==0
    db.transaction.assert_not_called()
    session=db.transaction.return_value.__enter__.return_value
    assert flags.set_many({"a":True,"b":False})==2
    assert [(c.args[0].name,c.args[0].enabled) for c in session.merge.call_args_list]==[("a",1),("b",0)]
