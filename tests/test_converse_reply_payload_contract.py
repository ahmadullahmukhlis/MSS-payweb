import pytest
from types import SimpleNamespace
from pyweb.converse import agent_reply_handler

def test_worker_rejects_invalid_payload_before_resolving_principal():
    resolved=[];sent=[]
    registry=SimpleNamespace(run=lambda principal,text:"reply")
    handler=agent_reply_handler(registry,lambda chat:resolved.append(chat) or {"id":1},lambda chat,text:sent.append((chat,text)))
    for payload in ({},{"chat_id":True,"text":"hi","update_id":1},{"chat_id":1,"text":" ","update_id":1},{"chat_id":1,"text":"x"*4001,"update_id":1}):
        with pytest.raises(ValueError):handler(payload)
    assert resolved==sent==[]
    handler({"chat_id":1,"text":"hello","update_id":1})
    assert sent==[(1,"reply")]
    registry.run=lambda *args:"é"*3000
    with pytest.raises(ValueError):handler({"chat_id":1,"text":"hello","update_id":2})
    assert len(sent)==1
