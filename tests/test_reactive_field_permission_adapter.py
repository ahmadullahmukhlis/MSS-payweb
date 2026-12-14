import pytest
from fastapi import HTTPException
from pydantic import BaseModel
from pyweb.reactive_field_permission_adapter import field_authorized
class Input(BaseModel):
    name:str
    role:str="viewer"
def test_fields():
    calls=[]
    run=field_authorized(lambda u,d:calls.append(d.name),lambda u,f:f=="name")
    run(1,Input(name="ok"))
    with pytest.raises(HTTPException):run(1,Input(name="bad",role="admin"))
    assert calls==["ok"]
