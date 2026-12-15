import pytest
from fastapi import HTTPException
from pyweb.nova_actions import RecordActions

def test_anonymous_record_operations_fail_before_lookup():
    service=RecordActions.__new__(RecordActions)
    for invoke in (lambda:service.detail(None,"orders",1),lambda:service.execute(None,"orders",1,"approve",{}),lambda:service._record(None,None,"orders",1,"view")):
        with pytest.raises(HTTPException) as error:invoke()
        assert error.value.status_code==401
