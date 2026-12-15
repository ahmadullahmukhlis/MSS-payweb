from unittest.mock import MagicMock
import pytest
from pyweb.advanced import Flags

def test_single_flag_requires_boolean():
    db=MagicMock()
    flags=Flags(db)
    for name,value in (("a","false"),("a",1),("",True),(" ",False)):
        with pytest.raises(ValueError):flags.set(name,value)
    db.transaction.assert_not_called()
    flags.set("a",False)
    session=db.transaction.return_value.__enter__.return_value
    assert session.merge.call_args.args[0].enabled==0
