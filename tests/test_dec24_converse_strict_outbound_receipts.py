import httpx
import pytest
from pyweb.converse_slack_sender import SlackSender,SlackDeliveryError
from pyweb.converse_telegram_sender import TelegramSender,TelegramDeliveryError

@pytest.fixture(params=["slack","telegram"])
def sender(request):
    state={"response":None,"calls":0}
    def provider(req):
        state["calls"]+=1
        return state["response"]
    with httpx.Client(transport=httpx.MockTransport(provider)) as client:
        if request.param=="slack":
            service=SlackSender("T1","xoxb-12345678",lambda *a:True,client=client)
            args=("T1","D1","hi","Ev1")
            good={"ok":True,"channel":"D1","ts":"1.2"}
            error=SlackDeliveryError
        else:
            service=TelegramSender("123:"+"a"*32,lambda *a:True,client=client)
            args=(7,"hi")
            good={"ok":True,"result":{"message_id":1,"chat":{"id":7,"type":"private"}}}
            error=TelegramDeliveryError
        yield service,args,good,error,state,client

def test_valid_delivery_and_close(sender):
    service,args,good,error,state,client=sender
    state["response"]=httpx.Response(200,json=good)
    assert service(*args)
    service.close()
    service.close()
    assert not client.is_closed
    with pytest.raises(RuntimeError):service(*args)
    assert state["calls"]==1

@pytest.mark.parametrize("headers",[{"Content-Length":"999999"},
    {"Content-Length":"1"},{"Content-Encoding":"gzip"},{"Transfer-Encoding":"chunked"}])
def test_invalid_framing(sender,headers):
    service,args,good,error,state,client=sender
    import json
    raw=json.dumps(good).encode()
    if headers.get("Content-Encoding")=="gzip":
        import gzip
        raw=gzip.compress(raw)
    state["response"]=httpx.Response(200,content=raw,headers=headers)
    with pytest.raises(error):service(*args)
    assert state["calls"]==1

def test_duplicate_json_denied(sender):
    service,args,good,error,state,client=sender
    import json
    raw=b'{"ok":false,'+json.dumps(good).encode()[1:]
    state["response"]=httpx.Response(200,content=raw)
    with pytest.raises(error):service(*args)

def test_async_policy_rejected_without_network(sender):
    service,args,good,error,state,client=sender
    async def permit(*args):return True
    service.authorize=permit
    with pytest.raises(TypeError):service(*args)
    assert state["calls"]==0
