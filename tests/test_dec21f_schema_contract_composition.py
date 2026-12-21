from pyweb.database_schema_required_tables import SchemaContract

def test_tables():
    c=SchemaContract({'items':['id','name'],'users':['id']})
    assert c.tables()==('items','users')

def test_columns():
    c=SchemaContract({'items':['id','name'],'users':['id']})
    assert c.columns('items')==('id','name')

def test_with_table():
    c=SchemaContract({'items':['id','name'],'users':['id']})
    assert c.with_table('orders',['id']).tables()==('items','orders','users')

def test_without_table():
    c=SchemaContract({'items':['id','name'],'users':['id']})
    assert c.without_table('users').tables()==('items',)

def test_with_columns():
    c=SchemaContract({'items':['id','name'],'users':['id']})
    assert c.with_columns('items',['qty']).columns('items')==('id','name','qty')

def test_merge():
    c=SchemaContract({'items':['id','name'],'users':['id']})
    assert c.merge(SchemaContract({'items':['qty']})).columns('items')==('id','name','qty')

def test_as_dict():
    c=SchemaContract({'items':['id','name'],'users':['id']})
    assert c.as_dict()['requirements']['users']==['id']

def test_from_dict():
    c=SchemaContract({'items':['id','name'],'users':['id']})
    assert SchemaContract.from_dict(c.as_dict()).as_dict()==c.as_dict()

def test_ready():
    c=SchemaContract({'items':['id','name'],'users':['id']})
    assert (setattr(c,'check',lambda db:{}) or c.ready(None))

def test_report():
    c=SchemaContract({'items':['id','name'],'users':['id']})
    assert (setattr(c,'check',lambda db:{}) or c.report(None))['columns']==3
