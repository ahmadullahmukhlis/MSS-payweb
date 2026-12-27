import asyncio
import pytest
from pyweb.orm_attribute_cast_registry import AttributeCasts,decode_authorized_attributes

def test_cast_authorization_preflight():
    calls=[]
    casts=AttributeCasts({"a":lambda v:calls.append(v) or int(v),"b":int},{"a":str,"b":str})
    rows={"a":"1","b":"2"}
    async def deny(actor,key,value):return key=="a"
    with pytest.raises(PermissionError):asyncio.run(decode_authorized_attributes(casts,rows,actor="owner",authorize=deny))
    assert not calls
    async def allow(actor,key,value):
        rows["b"]="99"
        return True
    assert asyncio.run(decode_authorized_attributes(casts,rows,actor="owner",authorize=allow))=={"a":1,"b":2}
    assert calls==["1"]
