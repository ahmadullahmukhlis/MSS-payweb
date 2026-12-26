import asyncio
import pytest
from pyweb.orm_attribute_changes import AttributeChanges,attribute_patch,async_apply_authorized_patch

def test_async_patch():
    original={"a":1,"b":2}
    patch=attribute_patch(AttributeChanges(original),{"a":3})
    async def authorize(actor,key,row):return actor=="owner"
    assert asyncio.run(async_apply_authorized_patch(original,patch,actor="owner",authorize=authorize))=={"a":3}
    with pytest.raises(PermissionError):
        asyncio.run(async_apply_authorized_patch(original,patch,actor="guest",authorize=authorize))
    assert original=={"a":1,"b":2}
