from pyweb.security import Signer

def test_sign_many():
    s=Signer(b'x'*32)
    t=s.sign_for('test',{'id':1})
    assert len(s.sign_many([1,2]))==2

def test_verify_many():
    s=Signer(b'x'*32)
    t=s.sign_for('test',{'id':1})
    assert s.verify_many(s.sign_many([1,2]))==(1,2)

def test_sign_many_for():
    s=Signer(b'x'*32)
    t=s.sign_for('test',{'id':1})
    assert len(s.sign_many_for('test',[1]))==1

def test_verify_many_for():
    s=Signer(b'x'*32)
    t=s.sign_for('test',{'id':1})
    assert s.verify_many_for('test',[t])==({'id':1},)

def test_verify_expected():
    s=Signer(b'x'*32)
    t=s.sign_for('test',{'id':1})
    assert s.verify_expected(t,{'id':1},purpose='test')=={'id':1}

def test_verify_field():
    s=Signer(b'x'*32)
    t=s.sign_for('test',{'id':1})
    assert s.verify_field('test',t,'id',1)=={'id':1}

def test_verify_object():
    s=Signer(b'x'*32)
    t=s.sign_for('test',{'id':1})
    assert s.verify_object('test',t)=={'id':1}

def test_verify_array():
    s=Signer(b'x'*32)
    t=s.sign_for('test',{'id':1})
    assert s.verify_array('test',s.sign_for('test',[1]))==[1]

def test_validate_many():
    s=Signer(b'x'*32)
    t=s.sign_for('test',{'id':1})
    assert s.validate_many([t,'invalid'],purpose='test')==(True,False)

def test_verify_allowed_fields():
    s=Signer(b'x'*32)
    t=s.sign_for('test',{'id':1})
    assert s.verify_allowed_fields('test',t,['id'])=={'id':1}
