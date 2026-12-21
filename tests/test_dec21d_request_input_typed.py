from pyweb.request_input import RequestInput

def test_has_all():
    i=RequestInput({'a':1,'b':None,'x':'1.25','n':{'a':2},'date':'2026-01-01','uuid':'12345678-1234-5678-1234-567812345678'})
    assert i.has_all('a','b')

def test_has_any():
    i=RequestInput({'a':1,'b':None,'x':'1.25','n':{'a':2},'date':'2026-01-01','uuid':'12345678-1234-5678-1234-567812345678'})
    assert i.has_any('b','missing')

def test_missing():
    i=RequestInput({'a':1,'b':None,'x':'1.25','n':{'a':2},'date':'2026-01-01','uuid':'12345678-1234-5678-1234-567812345678'})
    assert i.missing('missing')

def test_path():
    i=RequestInput({'a':1,'b':None,'x':'1.25','n':{'a':2},'date':'2026-01-01','uuid':'12345678-1234-5678-1234-567812345678'})
    assert i.path('n.a')==2

def test_required():
    i=RequestInput({'a':1,'b':None,'x':'1.25','n':{'a':2},'date':'2026-01-01','uuid':'12345678-1234-5678-1234-567812345678'})
    assert i.required('a')==1

def test_floating():
    i=RequestInput({'a':1,'b':None,'x':'1.25','n':{'a':2},'date':'2026-01-01','uuid':'12345678-1234-5678-1234-567812345678'})
    assert i.floating('x')==1.25

def test_decimal():
    i=RequestInput({'a':1,'b':None,'x':'1.25','n':{'a':2},'date':'2026-01-01','uuid':'12345678-1234-5678-1234-567812345678'})
    assert str(i.decimal('x'))=='1.25'

def test_mapping():
    i=RequestInput({'a':1,'b':None,'x':'1.25','n':{'a':2},'date':'2026-01-01','uuid':'12345678-1234-5678-1234-567812345678'})
    assert i.mapping('n')=={'a':2}

def test_date():
    i=RequestInput({'a':1,'b':None,'x':'1.25','n':{'a':2},'date':'2026-01-01','uuid':'12345678-1234-5678-1234-567812345678'})
    assert i.date('date').year==2026

def test_uuid():
    i=RequestInput({'a':1,'b':None,'x':'1.25','n':{'a':2},'date':'2026-01-01','uuid':'12345678-1234-5678-1234-567812345678'})
    assert str(i.uuid('uuid'))=='12345678-1234-5678-1234-567812345678'
