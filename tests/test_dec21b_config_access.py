from pyweb.config_cache import Config

def test_has():
    config=Config({'app':{'null':None,'name':'web','count':2,'debug':False,'items':[1,2]}})
    assert config.has('app.null') == True

def test_require():
    config=Config({'app':{'null':None,'name':'web','count':2,'debug':False,'items':[1,2]}})
    assert config.require('app.name') == 'web'

def test_get_many():
    config=Config({'app':{'null':None,'name':'web','count':2,'debug':False,'items':[1,2]}})
    assert config.get_many(['app.name','missing']) == {'app.name':'web','missing':None}

def test_has_all():
    config=Config({'app':{'null':None,'name':'web','count':2,'debug':False,'items':[1,2]}})
    assert config.has_all(['app.name','app.null']) == True

def test_has_any():
    config=Config({'app':{'null':None,'name':'web','count':2,'debug':False,'items':[1,2]}})
    assert config.has_any(['missing','app.name']) == True

def test_namespaces():
    config=Config({'app':{'null':None,'name':'web','count':2,'debug':False,'items':[1,2]}})
    assert config.namespaces() == ('app',)

def test_integer():
    config=Config({'app':{'null':None,'name':'web','count':2,'debug':False,'items':[1,2]}})
    assert config.integer('app.count') == 2

def test_boolean():
    config=Config({'app':{'null':None,'name':'web','count':2,'debug':False,'items':[1,2]}})
    assert config.boolean('app.debug') == False

def test_string():
    config=Config({'app':{'null':None,'name':'web','count':2,'debug':False,'items':[1,2]}})
    assert config.string('app.name') == 'web'

def test_array():
    config=Config({'app':{'null':None,'name':'web','count':2,'debug':False,'items':[1,2]}})
    assert config.array('app.items') == [1,2]
