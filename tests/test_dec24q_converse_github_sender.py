import json
import httpx
import pytest
from pyweb.converse_github_sender import GitHubSender,GitHubDeliveryError

URL="https://api.github.com/repos/example/project/issues/7"
TOKEN="synthetic_installation_token"

def setup(client,**options):
    return GitHubSender(42,"example","project",options.get("token_for",lambda r:TOKEN),
                        options.get("authorize",lambda *a:True),client=client)

def test_reply_handler_compatible_transport():
    def handler(request):
        assert str(request.url)==URL+"/comments"
        assert request.headers["authorization"]=="Bearer "+TOKEN
        assert json.loads(request.content)=={"body":"    @person\n    <b>text</b>"}
        return httpx.Response(201,json={"id":8,"issue_url":URL})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with setup(client) as send:
            assert send(42,7,"@person\n<b>text</b>",6)=={"repository_id":42,"issue_number":7,"comment_id":8}
        assert not client.is_closed
        with pytest.raises(RuntimeError):send(42,7,"text",6)

def test_destination_and_policy_preflight():
    with httpx.Client(transport=httpx.MockTransport(lambda r:pytest.fail("Unexpected request"))) as client:
        send=setup(client)
        for args in ((43,7,"text",6),(42,True,"text",6),(42,7,"",6),(42,7,"x"*4001,6)):
            with pytest.raises(ValueError):send(*args)
        send=setup(client,authorize=lambda *a:False,token_for=lambda r:pytest.fail("Unexpected token"))
        with pytest.raises(PermissionError):send(42,7,"text",6)

@pytest.mark.parametrize("status,row",[(302,{}),(500,{}),(201,{"id":True,"issue_url":URL}),
    (201,{"id":8,"issue_url":URL.replace("/7","/9")})])
def test_unconfirmed_outcomes_not_retried(status,row):
    calls=[]
    def handler(request):
        calls.append(request)
        return httpx.Response(status,json=row,headers={"location":"https://elsewhere.test"})
    with httpx.Client(transport=httpx.MockTransport(handler),follow_redirects=True) as client:
        with pytest.raises(GitHubDeliveryError,match="could not be confirmed"):
            setup(client)(42,7,"text",6)
    assert len(calls)==1

def test_response_budget():
    with httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(201,content=b"x"*65537))) as client:
        with pytest.raises(GitHubDeliveryError):setup(client)(42,7,"text",6)
