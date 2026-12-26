import asyncio
import pytest
from pyweb.notification_locale_selection import async_localized_render_delivery

def test_localized_render():
    async def render(identifier,locale,payload):
        return {"message":payload["message"],"recipient":identifier}
    result=asyncio.run(async_localized_render_delivery({"en":{"message":"Hello"},"ps":{"message":"Salam"}},[("a","ps-AF"),("b","fr")],render,default="en",authorize=lambda *args:True))
    assert result["a"]=={"locale":"ps","payload":{"message":"Salam","recipient":"a"}}
    assert result["b"]["locale"]=="en"

def test_no_render_before_authorization():
    calls=[]
    with pytest.raises(PermissionError):
        asyncio.run(async_localized_render_delivery({"en":{"message":"Hi"}},[("a","en"),("b","en")],lambda *args:calls.append(args),default="en",authorize=lambda identifier,locale:identifier=="a"))
    assert not calls
