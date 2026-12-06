import pytest
from pydantic import BaseModel, ConfigDict
from fastapi.testclient import TestClient
from pyweb import Application
from pyweb.reactive import Components


class Input(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    value:int


def make():
    state={'value':0,'calls':0}
    def handler(user,data):
        state['calls']+=1
        state['value']=data.value
    components=Components(lambda user,name:True,authorize_action=lambda user,name,action:action=='set',max_data_bytes=64)
    components.register('counter','<p>{{ value }}</p><span>{{ text }}</span>',
        lambda user:{'value':state['value'],'text':'<script>alert(1)</script>'},
        {'set':(Input,handler),'remove':(Input,handler)})
    app=Application()
    app.include_router(components.router(lambda:{'id':1}))
    return TestClient(app),state


def test_action_policy_and_no_store():
    client,state=make()
    with client:
        r=client.get('/components/counter')
        assert r.headers['cache-control']=='no-store'
        assert '&lt;script&gt;' in r.json()['html']
        denied=client.post('/components/counter',json={'action':'remove','data':{'value':2}})
        assert denied.status_code==403 and state['calls']==0
        assert denied.headers['cache-control']=='no-store'
        result=client.post('/components/counter',json={'action':'set','data':{'value':3}})
        assert result.status_code==200 and state['calls']==1
        assert '<p>3</p>' in result.json()['html']


def test_invalid_data_never_reaches_handler():
    client,state=make()
    with client:
        r=client.post('/components/counter',json={'action':'set','data':{'value':'private-secret'}})
        assert r.status_code==422 and 'private-secret' not in r.text
        r=client.post('/components/counter',json={'action':'set','data':{'value':'x'*100}})
        assert r.status_code==413
        assert state['calls']==0


def test_registration_is_explicit():
    components=Components(lambda user,name:True)
    for name,actions in [('bad-name',{}),('ok',{'bad-name':(Input,lambda u,d:None)}),('ok',{'set':(dict,lambda u,d:None)})]:
        with pytest.raises((TypeError,ValueError)):
            components.register(name,'<p>ok</p>',lambda user:{},actions)
    assert not components.components
