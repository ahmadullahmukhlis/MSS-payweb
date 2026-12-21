from pyweb.broadcast_event_schema_registry import EventSchemas

def test_names():
    e=EventSchemas({'order':{'id':int,'ready':bool}})
    p={'id':1,'ready':True}
    assert e.names()==('order',)

def test_has():
    e=EventSchemas({'order':{'id':int,'ready':bool}})
    p={'id':1,'ready':True}
    assert e.has('order')

def test_fields():
    e=EventSchemas({'order':{'id':int,'ready':bool}})
    p={'id':1,'ready':True}
    assert e.fields('order')=={'id':int,'ready':bool}

def test_catalog():
    e=EventSchemas({'order':{'id':int,'ready':bool}})
    p={'id':1,'ready':True}
    assert e.catalog()=={'order':{'id':'int','ready':'bool'}}

def test_validate():
    e=EventSchemas({'order':{'id':int,'ready':bool}})
    p={'id':1,'ready':True}
    assert e.validate('order',p)==p

def test_valid():
    e=EventSchemas({'order':{'id':int,'ready':bool}})
    p={'id':1,'ready':True}
    assert e.valid('order',p) and not e.valid('order',{'id':True,'ready':True})

def test_with_schema():
    e=EventSchemas({'order':{'id':int,'ready':bool}})
    p={'id':1,'ready':True}
    assert e.with_schema('paid',{'id':int}).has('paid')

def test_without_schema():
    e=EventSchemas({'order':{'id':int,'ready':bool}})
    p={'id':1,'ready':True}
    assert not e.with_schema('paid',{}).without_schema('paid').has('paid')

def test_validate_many():
    e=EventSchemas({'order':{'id':int,'ready':bool}})
    p={'id':1,'ready':True}
    assert e.validate_many([('order',p)])==(('order',p),)

def test_publish_many():
    e=EventSchemas({'order':{'id':int,'ready':bool}})
    p={'id':1,'ready':True}
    assert (setattr(e,'publish',lambda t,c,n,p:n) or e.publish_many(None,'x',[('order',p)]))==('order',)
