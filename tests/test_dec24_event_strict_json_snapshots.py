import asyncio
import pytest
from pyweb.events_listener_payload_isolation import json_snapshot,contract_listener,async_contract_listener,payload_field_contract

def test_nested_non_string_keys_rejected():
    with pytest.raises(ValueError,match="string"):
        json_snapshot({"nested":[{1:"x","1":"y"}]})

def test_multibyte_budget():
    assert json_snapshot("é",max_bytes=4)=="é"
    with pytest.raises(ValueError,match="budget"):
        json_snapshot("é",max_bytes=3)

def test_deep_and_circular_payloads():
    cyclic=[]
    cyclic.append(cyclic)
    with pytest.raises(ValueError,match="nesting"):
        json_snapshot(cyclic)
    value=0
    for _ in range(70):
        value=[value]
    with pytest.raises(ValueError,match="nesting"):
        json_snapshot(value)

@pytest.mark.parametrize("value",[float("nan"),float("inf")])
def test_nonfinite_values(value):
    with pytest.raises(ValueError):
        json_snapshot({"value":value})

def test_large_custom_contract_limit():
    value={"text":"a"*70000}
    callback=contract_listener(lambda p:p,allowed=["text"],max_bytes=80000)
    assert callback(value)==value
    with pytest.raises(ValueError):
        payload_field_contract(value,allowed=["text"])

def test_async_contract_limit_and_isolation():
    value={"items":[1],"text":"a"*70000}
    async def listener(payload):
        payload["items"].append(2)
        return payload
    callback=async_contract_listener(listener,allowed=["items","text"],max_bytes=80000)
    result=asyncio.run(callback(value))
    assert result["items"]==[1,2]
    assert value["items"]==[1]

def test_contract_rejects_before_listener():
    def listener(payload):
        pytest.fail("Listener must not execute")
    callback=contract_listener(listener,required=["id"],allowed=["id"])
    with pytest.raises(ValueError):
        callback({"other":1})
