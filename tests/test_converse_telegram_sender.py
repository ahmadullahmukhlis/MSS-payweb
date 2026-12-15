import json
import httpx,pytest
from pyweb.converse_telegram_sender import TelegramSender,TelegramDeliveryError

def test_sender_uses_plain_text_and_validates_receipt():
    token="123:"+"a"*32
    seen=[]
    result={"ok":True,"result":{"message_id":1,"chat":{"id":7,"type":"private"}}}
    def handle(req):
        seen.append(req)
        assert req.url.host=="api.telegram.org" and req.url.path=="/bot"+token+"/sendMessage"
        data=json.loads(req.content)
        assert data=={"chat_id":7,"text":"hello","link_preview_options":{"is_disabled":True}}
        return httpx.Response(200,json=result)
    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        with TelegramSender(token,lambda chat:chat==7,client=client) as send:
            with pytest.raises(PermissionError):send(8,"hello")
            assert not seen
            assert send(7,"hello")=={"chat_id":7,"message_id":1}
            result["result"]["chat"]["id"]=8
            with pytest.raises(TelegramDeliveryError) as error:send(7,"hello")
            assert token not in str(error.value)
        assert not client.is_closed

def test_sender_does_not_retry_or_follow_redirect():
    token="123:"+"a"*32
    seen=[]
    def handle(req):
        seen.append(req.url.host)
        return httpx.Response(307,headers={"Location":"https://example.test/"})
    with httpx.Client(transport=httpx.MockTransport(handle),follow_redirects=True) as client:
        send=TelegramSender(token,lambda chat:True,client=client)
        with pytest.raises(TelegramDeliveryError):send(7,"hello")
    assert seen==["api.telegram.org"]
