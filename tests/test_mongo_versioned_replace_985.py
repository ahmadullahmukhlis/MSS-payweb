from unittest.mock import Mock
import pytest
from pyweb.mongo_store import Documents

def test_replace_is_version_fenced():
    c=Mock();c.replace_one.return_value.matched_count=1
    docs=Documents(c,"tenant",fields=["name","note"])
    assert docs.replace("a",2,{"name":"new"})
    c.replace_one.assert_called_once_with({"tenant":"tenant","_id":"tenant:a","version":2},{"tenant":"tenant","_id":"tenant:a","version":3,"name":"new"})
    c.replace_one.return_value.matched_count=0
    assert not docs.replace("a",2,{"name":"new"})
    with pytest.raises(ValueError):docs.replace("a",2,{"tenant":"other"})
