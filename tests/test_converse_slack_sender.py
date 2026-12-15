import json
import httpx,pytest
from pyweb.converse_slack_sender import SlackSender,SlackDeliveryError

def test_sender_enforces_policy_and_disables_markup():
    requests=[]
    result={"ok":True,"channel":"D1","ts":"123.456"}
    def handle(req):
        requests.append(req)
        assert req.url.host=="slack.com" and req.url.path=="/api/chat.postMessage"
        assert req.headers["Authorization"]=="Bearer xoxb-12345678"
        body=json.loads(req.content)
        assert body["text"]=="&lt;!here&gt; &amp; hi"
        assert body["mrkdwn"] is False and body["unfurl_links"] is False
        return httpx.Response(200,json=result)
    with httpx.Client(transport=httpx.MockTransport(handle),follow_redirects=True) as client:
        with SlackSender("T1","xoxb-12345678",lambda t,c,e:c=="D1",client=client) as send:
            with pytest.raises(PermissionError):send("T1","D2","hi","Ev1")
            assert not requests
            assert send("T1","D1","<!here> & hi","Ev1")=={"channel":"D1","message_ts":"123.456"}
            result["ok"]=False
            with pytest.raises(SlackDeliveryError):send("T1","D1","<!here> & hi","Ev2")
        assert not client.is_closed

def test_redirect_does_not_forward_credential():
    seen=[]
    def handle(req):
        seen.append(req.url.host)
        return httpx.Response(307,headers={"Location":"https://other.example.test/"})
    with httpx.Client(transport=httpx.MockTransport(handle),follow_redirects=True) as client:
        sender=SlackSender("T1","xoxb-12345678",lambda *args:True,client=client)
        with pytest.raises(SlackDeliveryError):sender("T1","D1","hello","Ev1")
    assert seen==["slack.com"]
