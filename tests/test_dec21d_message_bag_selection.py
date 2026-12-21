from pyweb.message_bag import MessageBag

def test_is_empty():
    b=MessageBag({'name':['Required','Invalid'],'email':['Required']})
    assert not b.is_empty()

def test_has_all():
    b=MessageBag({'name':['Required','Invalid'],'email':['Required']})
    assert b.has_all('name','email')

def test_has_any():
    b=MessageBag({'name':['Required','Invalid'],'email':['Required']})
    assert b.has_any('missing','email')

def test_only():
    b=MessageBag({'name':['Required','Invalid'],'email':['Required']})
    assert b.only('name').count()==2

def test_except_fields():
    b=MessageBag({'name':['Required','Invalid'],'email':['Required']})
    assert b.except_fields('name').keys()==('email',)

def test_field_count():
    b=MessageBag({'name':['Required','Invalid'],'email':['Required']})
    assert b.field_count('name')==2

def test_first_messages():
    b=MessageBag({'name':['Required','Invalid'],'email':['Required']})
    assert b.first_messages()=={'name':'Required','email':'Required'}

def test_matching():
    b=MessageBag({'name':['Required','Invalid'],'email':['Required']})
    assert b.matching('n*').keys()==('name',)

def test_prefix():
    b=MessageBag({'name':['Required','Invalid'],'email':['Required']})
    assert b.prefix('user').has('user.name')

def test_format():
    b=MessageBag({'name':['Required','Invalid'],'email':['Required']})
    assert b.format()[0]=='name: Required'
