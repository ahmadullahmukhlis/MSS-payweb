from pyweb.security_audit_context_projection import audit_fields, audit_required, audit_json, audit_record, audit_records, audit_projector, audit_context_merge, audit_renamed, audit_context_size, emit_audit

def test_audit_fields():
    assert audit_fields(['action'])==('action',)


def test_audit_required():
    assert audit_required({'action':'read'},['action'],['action'])=={'action':'read'}


def test_audit_json():
    assert audit_json({'token':'secret'},['token'])=='{"token":"[REDACTED]"}'


def test_audit_record():
    assert audit_record('read',{'id':1},['id'],clock=lambda:1)['at']==1


def test_audit_records():
    assert audit_records([{'id':1}],['id'])==({'id':1},)


def test_audit_projector():
    assert audit_projector(['id'])({'id':1,'hidden':2})=={'id':1}


def test_audit_context_merge():
    assert audit_context_merge({'a':1},{'b':2},['a','b'])=={'a':1,'b':2}


def test_audit_renamed():
    assert audit_renamed({'token':'secret'},{'token':'credential'})=={'credential':'[REDACTED]'}


def test_audit_context_size():
    assert audit_context_size({'a':1},['a'])==7


def test_emit_audit():
    assert emit_audit(lambda r:None,'read',{},[],clock=lambda:1)['action']=='read'
