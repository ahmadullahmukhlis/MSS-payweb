import pytest
from unittest.mock import Mock
from pyweb.scout import MeiliEngine

def test_task_identifiers_have_explicit_range():
    e=object.__new__(MeiliEngine)
    e.index="items"
    e._call=Mock(return_value={"uid":0,"indexUid":"items","status":"succeeded"})
    assert e.task(0)=="succeeded"
    assert e._task({"taskUid":2**63-1})==2**63-1
    for invalid in (-1,True,2**63):
        with pytest.raises(ValueError):e.task(invalid)
        with pytest.raises(ValueError):e._task({"taskUid":invalid})
    assert e._call.call_count==1
