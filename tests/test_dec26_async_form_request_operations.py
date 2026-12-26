import asyncio
import pytest
from fastapi import HTTPException
from pyweb.form_request_async import AsyncFormRequest
from pyweb.validation import ValidationError

def run(coro):
    return asyncio.run(coro)

def contract(**options):
    async def prepare(data):
        if "name" in data:data["name"]=data["name"].strip()
        return data
    return AsyncFormRequest({"name":"required|string","note":"sometimes|string"},
                            **{"authorize":lambda *a:True,"prepare":prepare,**options})

def test_validated_input():
    assert run(contract().validated_input_async({"name":" A "})).string("name")=="A"

def test_only():
    assert run(contract().validate_only_async({"name":" A ","note":"x"},"name"))=={"name":"A"}

def test_except():
    assert run(contract().validate_except_async({"name":" A ","note":"x"},"note"))=={"name":"A"}

def test_required():
    with pytest.raises(ValidationError):
        run(contract().validate_required_async({"name":"A"},"note"))

def test_fallback_isolation():
    fallback={"items":[]}
    result=run(contract().validate_or_async({},fallback))
    result["items"].append(1)
    assert fallback=={"items":[]}

def test_callback():
    async def callback(data):return data["name"].lower()
    assert run(contract().validate_with_async({"name":" A "},callback))=="a"

def test_transform():
    async def upper(value):return value.upper()
    assert run(contract().validate_transform_async({"name":" a "},{"name":upper}))=={"name":"A"}

def test_authorization():
    with pytest.raises(HTTPException) as e:
        run(contract(authorize=lambda *a:False).authorized_validation_async("user",None,{}))
    assert e.value.status_code==403

def test_batch_errors():
    result=run(contract().batch_errors_async([{"name":"A"},{}]))
    assert list(result)==[1] and "name" in result[1]

def test_authorized_batch():
    assert run(contract().authorized_batch_async("actor",None,[{"name":" A "}]))==({"name":"A"},)
    with pytest.raises(ValueError):
        run(contract().authorized_batch_async("actor",None,[{},{}],maximum=1))
