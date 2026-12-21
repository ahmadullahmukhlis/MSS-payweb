from pyweb.event_payload_projection import exclude_payload,rename_payload,project_with_defaults,project_nested,projection_callback,project_batch,project_checked,project_transform,projection_report,project_bounded_json

def test_exclude_payload():
    p={'id':1,'secret':'x','data':{'value':2}}
    assert exclude_payload(p,['secret'])=={'id':1,'data':{'value':2}}

def test_rename_payload():
    p={'id':1,'secret':'x','data':{'value':2}}
    assert rename_payload(p,{'id':'event_id'})=={'event_id':1}

def test_project_with_defaults():
    p={'id':1,'secret':'x','data':{'value':2}}
    assert project_with_defaults(p,['id','name'],{'name':'unknown'})=={'id':1,'name':'unknown'}

def test_project_nested():
    p={'id':1,'secret':'x','data':{'value':2}}
    assert project_nested(p,{'data':['value']})=={'data':{'value':2}}

def test_projection_callback():
    p={'id':1,'secret':'x','data':{'value':2}}
    assert projection_callback(['id'])(p)=={'id':1}

def test_project_batch():
    p={'id':1,'secret':'x','data':{'value':2}}
    assert project_batch([p,p],['id'])==({'id':1},{'id':1})

def test_project_checked():
    p={'id':1,'secret':'x','data':{'value':2}}
    assert project_checked(p,['id'],{'id':lambda v:v>0})=={'id':1}

def test_project_transform():
    p={'id':1,'secret':'x','data':{'value':2}}
    assert project_transform(p,{'id':str})=={'id':'1'}

def test_projection_report():
    p={'id':1,'secret':'x','data':{'value':2}}
    assert projection_report(p,['id'])['excluded']==('secret','data')

def test_project_bounded_json():
    p={'id':1,'secret':'x','data':{'value':2}}
    assert project_bounded_json(p,['id'])==b'{"id":1}'
