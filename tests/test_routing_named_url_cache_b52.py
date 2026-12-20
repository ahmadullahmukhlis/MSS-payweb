import pytest
from fastapi import FastAPI
from pyweb.routing_named_url_cache import NamedUrls
def setup(**kw):
    app=FastAPI()
    @app.get('/items/{id}',name='item')
    def item(id:int):return id
    return app,NamedUrls(app,**kw)

def test_path():
    a,c=setup();assert c.path('item',id=1)=='/items/1'

def test_hit():
    a,c=setup();c.path('item',id=1);c.path('item',id=1);assert c.stats().hits==1

def test_bypass():
    a,c=setup();assert c.resolve('item',{'id':1},cache=False)=='/items/1' and c.stats().currsize==0

def test_capacity():
    a,c=setup(max_entries=1);c.path('item',id=1);c.path('item',id=2);assert c.stats().currsize==1

def test_invalidate():
    a,c=setup();c.path('item',id=1);c.invalidate();assert c.stats().currsize==0

def test_new_route():
    a,c=setup();c.path('item',id=1);a.add_api_route('/new',lambda:None,name='new');assert c.path('new')=='/new' and c.stats().currsize==1

def test_boolean():
    a,c=setup()
    with pytest.raises(ValueError):c.path('item',id=True)

def test_long_value():
    a,c=setup()
    with pytest.raises(ValueError):c.path('item',id='x'*4097)

def test_bad_policy():
    a,c=setup()
    with pytest.raises(ValueError):c.resolve('item',{'id':1},cache=1)

def test_bad_mapping():
    a,c=setup()
    with pytest.raises(ValueError):c.resolve('item',[])
