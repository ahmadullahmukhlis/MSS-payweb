from pyweb.validation_mapping_keys import key_schema,key_errors,require_keys,project_keys,default_keys,field_errors,exclusive_keys,dependent_keys,non_null_keys,mapping_batch

def test_key_schema():
    assert key_schema(['a'],['b'])==(frozenset({'a'}),frozenset({'b'}))

def test_key_errors():
    assert key_errors({'x':1},required=['a'])=={'missing':('a',),'unexpected':('x',)}

def test_require_keys():
    assert require_keys({'a':1},required=['a'])=={'a':1}

def test_project_keys():
    assert project_keys({'a':1,'x':2},required=['a'])=={'a':1}

def test_default_keys():
    assert default_keys({'a':1},{'b':2},required=['a'],optional=['b'])=={'a':1,'b':2}

def test_field_errors():
    assert field_errors({'a':0},{'a':lambda v:v>0,'b':lambda v:True})=={'a':'invalid','b':'missing'}

def test_exclusive_keys():
    assert not exclusive_keys({'a':1,'b':2},['a','b'])

def test_dependent_keys():
    assert not dependent_keys({'card':1},{'card':['token']})

def test_non_null_keys():
    assert non_null_keys({'a':False},['a'])

def test_mapping_batch():
    assert mapping_batch([{'a':1}],required=['a'])==({'a':1},)
