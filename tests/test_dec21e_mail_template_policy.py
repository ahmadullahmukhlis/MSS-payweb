from pyweb.mail_template_context import required_context,context_missing,context_only,context_except,context_merge,context_defaults,context_validate,context_batch,context_with,context_json

def test_required_context():
    assert required_context({'name':'Ada'},'name')=={'name':'Ada'}

def test_context_missing():
    assert context_missing({'a':None},['a','b'])==('a','b')

def test_context_only():
    assert context_only({'a':1,'b':2},['a'])=={'a':1}

def test_context_except():
    assert context_except({'a':1,'b':2},['b'])=={'a':1}

def test_context_merge():
    assert context_merge({'a':1},{'a':2})=={'a':2}

def test_context_defaults():
    assert context_defaults({'a':1},{'a':2,'b':3})=={'a':1,'b':3}

def test_context_validate():
    assert not context_validate({},required=['a'])

def test_context_batch():
    assert context_batch([{'a':1},{'a':2}],required=['a'])==({'a':1},{'a':2})

def test_context_with():
    assert context_with({'a':1},'b',2)=={'a':1,'b':2}

def test_context_json():
    assert context_json({'a':1})=='{"a":1}'
