from pyweb.message_bag import MessageBag

def test_remove():
    b=MessageBag({'a':['required','invalid'],'b':['required']})
    assert b.remove('a','required').get('a')==('invalid',)

def test_replace():
    b=MessageBag({'a':['required','invalid'],'b':['required']})
    assert b.replace('a',['new']).get('a')==('new',)

def test_rename():
    b=MessageBag({'a':['required','invalid'],'b':['required']})
    assert b.rename('a','c').has('c')

def test_map_messages():
    b=MessageBag({'a':['required','invalid'],'b':['required']})
    assert b.map_messages(lambda k,m:m.upper()).first('a')=='REQUIRED'

def test_filter_messages():
    b=MessageBag({'a':['required','invalid'],'b':['required']})
    assert b.filter_messages(lambda k,m:m=='invalid').count()==1

def test_unique_messages():
    b=MessageBag({'a':['required','invalid'],'b':['required']})
    assert b.unique_messages()==('required','invalid')

def test_flatten():
    b=MessageBag({'a':['required','invalid'],'b':['required']})
    assert b.flatten()==(('a','required'),('a','invalid'),('b','required'))

def test_from_pairs():
    b=MessageBag({'a':['required','invalid'],'b':['required']})
    assert MessageBag.from_pairs(b.flatten()).as_dict()==b.as_dict()

def test_field_summary():
    b=MessageBag({'a':['required','invalid'],'b':['required']})
    assert b.field_summary()['a']=={'count':2,'first':'required'}

def test_unprefix():
    b=MessageBag({'a':['required','invalid'],'b':['required']})
    assert b.prefix('form').unprefix('form').as_dict()==b.as_dict()
