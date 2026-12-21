from pyweb.config_cache import Config

def test_all():
    c=Config({'app':{'debug':False,'name':'Demo'},'db':{'port':5432}})
    assert c.all()['app']['name']=='Demo'

def test_mapping():
    c=Config({'app':{'debug':False,'name':'Demo'},'db':{'port':5432}})
    assert c.mapping('app')=={'debug':False,'name':'Demo'}

def test_floating():
    c=Config({'app':{'debug':False,'name':'Demo'},'db':{'port':5432}})
    assert c.floating('db.port')==5432.0

def test_keys():
    c=Config({'app':{'debug':False,'name':'Demo'},'db':{'port':5432}})
    assert c.keys('app')==('debug','name')

def test_with_value():
    c=Config({'app':{'debug':False,'name':'Demo'},'db':{'port':5432}})
    assert c.with_value('app.debug',True).boolean('app.debug') and not c.boolean('app.debug')

def test_without():
    c=Config({'app':{'debug':False,'name':'Demo'},'db':{'port':5432}})
    assert not c.without('app.name').has('app.name')

def test_overlay():
    c=Config({'app':{'debug':False,'name':'Demo'},'db':{'port':5432}})
    assert c.overlay({'app':{'debug':True}}).string('app.name')=='Demo'

def test_only():
    c=Config({'app':{'debug':False,'name':'Demo'},'db':{'port':5432}})
    assert c.only('db.port').all()=={'db':{'port':5432}}

def test_missing():
    c=Config({'app':{'debug':False,'name':'Demo'},'db':{'port':5432}})
    assert c.missing(['app.name','app.x'])==('app.x',)

def test_with_defaults():
    c=Config({'app':{'debug':False,'name':'Demo'},'db':{'port':5432}})
    assert c.with_defaults({'app':{'name':'Other','locale':'en'}}).string('app.name')=='Demo'
