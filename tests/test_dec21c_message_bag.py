from pyweb.message_bag import MessageBag
def bag(): return MessageBag({'email':['Required','Invalid'],'name':['Required']})
def test_all(): assert bag().all()==['Required','Invalid','Required']
def test_get(): assert bag().get('email')==('Required','Invalid')
def test_first(): assert bag().first('email')=='Required'
def test_has(): assert bag().has('email') and not bag().has('missing')
def test_count(): assert bag().count()==3
def test_keys(): assert bag().keys()==('email','name')
def test_any(): assert bag().any() and not MessageBag().any()
def test_as_dict():
    b=bag(); b.as_dict()['email'].clear()
    assert b.count()==3
def test_add():
    b=bag()
    assert b.add('email','Required').count()==3 and b.add('email','New').count()==4
def test_merge(): assert bag().merge(MessageBag({'new':['Oops']})).has('new')
