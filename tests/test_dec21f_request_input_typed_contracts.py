from pyweb.request_input import RequestInput

def test_enum():
    from datetime import timezone
    p=RequestInput({'n':'12','choice':'a','when':'2026-01-01T00:00:00Z','tags':['a','b'],'items':[{'id':1}],'blank':'  ','null':None,'id':'123e4567-e89b-42d3-a456-426614174000'})
    assert p.enum('choice',['a','b'])=='a'

def test_instant():
    from datetime import timezone
    p=RequestInput({'n':'12','choice':'a','when':'2026-01-01T00:00:00Z','tags':['a','b'],'items':[{'id':1}],'blank':'  ','null':None,'id':'123e4567-e89b-42d3-a456-426614174000'})
    assert p.instant('when').tzinfo is timezone.utc

def test_integer_range():
    from datetime import timezone
    p=RequestInput({'n':'12','choice':'a','when':'2026-01-01T00:00:00Z','tags':['a','b'],'items':[{'id':1}],'blank':'  ','null':None,'id':'123e4567-e89b-42d3-a456-426614174000'})
    assert p.integer_range('n',1,20)==12

def test_string_array():
    from datetime import timezone
    p=RequestInput({'n':'12','choice':'a','when':'2026-01-01T00:00:00Z','tags':['a','b'],'items':[{'id':1}],'blank':'  ','null':None,'id':'123e4567-e89b-42d3-a456-426614174000'})
    assert p.string_array('tags')==['a','b']

def test_record_array():
    from datetime import timezone
    p=RequestInput({'n':'12','choice':'a','when':'2026-01-01T00:00:00Z','tags':['a','b'],'items':[{'id':1}],'blank':'  ','null':None,'id':'123e4567-e89b-42d3-a456-426614174000'})
    assert p.record_array('items')==[{'id':1}]

def test_trimmed():
    from datetime import timezone
    p=RequestInput({'n':'12','choice':'a','when':'2026-01-01T00:00:00Z','tags':['a','b'],'items':[{'id':1}],'blank':'  ','null':None,'id':'123e4567-e89b-42d3-a456-426614174000'})
    assert p.trimmed('blank')==''

def test_nullable():
    from datetime import timezone
    p=RequestInput({'n':'12','choice':'a','when':'2026-01-01T00:00:00Z','tags':['a','b'],'items':[{'id':1}],'blank':'  ','null':None,'id':'123e4567-e89b-42d3-a456-426614174000'})
    assert p.nullable('null',int) is None

def test_require_fields():
    from datetime import timezone
    p=RequestInput({'n':'12','choice':'a','when':'2026-01-01T00:00:00Z','tags':['a','b'],'items':[{'id':1}],'blank':'  ','null':None,'id':'123e4567-e89b-42d3-a456-426614174000'})
    assert p.require_fields('choice')=={'choice':'a'}

def test_uuid_version():
    from datetime import timezone
    p=RequestInput({'n':'12','choice':'a','when':'2026-01-01T00:00:00Z','tags':['a','b'],'items':[{'id':1}],'blank':'  ','null':None,'id':'123e4567-e89b-42d3-a456-426614174000'})
    assert p.uuid_version('id').version==4

def test_nested():
    from datetime import timezone
    p=RequestInput({'n':'12','choice':'a','when':'2026-01-01T00:00:00Z','tags':['a','b'],'items':[{'id':1}],'blank':'  ','null':None,'id':'123e4567-e89b-42d3-a456-426614174000'})
    assert RequestInput({'a':{'b':1}}).nested('a').required('b')==1
