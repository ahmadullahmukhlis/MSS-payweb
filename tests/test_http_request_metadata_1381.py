from datetime import datetime,timezone
import pytest
from pyweb.http_client import ServiceHttp

@pytest.mark.parametrize("method,args,header,value,bad",[
 ("if_unmodified_since",(datetime(2026,1,1,tzinfo=timezone.utc),),"if-unmodified-since","Thu, 01 Jan 2026 00:00:00 GMT",(datetime(2026,1,1),)),
 ("with_byte_range",(1,9),"range","bytes=1-9",(9,1)),
 ("with_user_agent",("App/1",),"user-agent","App/1",("a\n",)),
 ("with_content_language",("ps-AF",),"content-language","ps-AF",("*",)),
 ("accept_charset",("utf-8",),"accept-charset","utf-8",("utf 8",)),
])
def test_header_helpers(method,args,header,value,bad):
    with ServiceHttp("https://example.com") as client:
        assert dict(getattr(client,method)(*args)._options.headers)[header]==value
        assert header not in dict(client._options.headers)
        with pytest.raises(ValueError):getattr(client,method)(*bad)
