from pyweb.queue_job_payload_envelope import JobPayload

def test_validate():
    p=JobPayload.build('order',{'id':1,'active':True})
    assert p.validate()=={'id':1,'active':True}

def test_size():
    p=JobPayload.build('order',{'id':1,'active':True})
    assert p.size()==22

def test_digest():
    p=JobPayload.build('order',{'id':1,'active':True})
    assert len(p.digest())==64

def test_with_payload():
    p=JobPayload.build('order',{'id':1,'active':True})
    assert p.with_payload({'id':2}).decode()=={'id':2}

def test_select():
    p=JobPayload.build('order',{'id':1,'active':True})
    assert p.select(['id']).decode()=={'id':1}

def test_require_fields():
    p=JobPayload.build('order',{'id':1,'active':True})
    assert p.require_fields('id')=={'id':1}

def test_as_dict():
    p=JobPayload.build('order',{'id':1,'active':True})
    assert p.as_dict()['name']=='order'

def test_from_dict():
    p=JobPayload.build('order',{'id':1,'active':True})
    assert JobPayload.from_dict(p.as_dict())==p

def test_to_json():
    p=JobPayload.build('order',{'id':1,'active':True})
    assert 'order' in p.to_json()

def test_from_json():
    p=JobPayload.build('order',{'id':1,'active':True})
    assert JobPayload.from_json(p.to_json())==p
