from pyweb.notification_template_catalog import NotificationCatalog

def test_available_locales():
    c=NotificationCatalog({('hello','en'):'Hello {{ name }}',('hello','ps'):'{{ name }}',('bye','en'):'Bye'})
    assert c.available_locales()==('en','ps')

def test_coverage():
    c=NotificationCatalog({('hello','en'):'Hello {{ name }}',('hello','ps'):'{{ name }}',('bye','en'):'Bye'})
    assert c.coverage('ps')=={'total':2,'present':1,'missing':('bye',)}

def test_with_fallback():
    c=NotificationCatalog({('hello','en'):'Hello {{ name }}',('hello','ps'):'{{ name }}',('bye','en'):'Bye'})
    assert c.with_fallback('ps').fallback=='ps'

def test_without_template():
    c=NotificationCatalog({('hello','en'):'Hello {{ name }}',('hello','ps'):'{{ name }}',('bye','en'):'Bye'})
    assert not c.without_template('hello','ps').has_template('hello','ps')

def test_variable_mismatches():
    c=NotificationCatalog({('hello','en'):'Hello {{ name }}',('hello','ps'):'{{ name }}',('bye','en'):'Bye'})
    assert c.variable_mismatches('hello','ps')=={'missing':(),'extra':()}

def test_audit_locale():
    c=NotificationCatalog({('hello','en'):'Hello {{ name }}',('hello','ps'):'{{ name }}',('bye','en'):'Bye'})
    assert c.audit_locale('ps')['missing']==('bye',)

def test_render_batch():
    c=NotificationCatalog({('hello','en'):'Hello {{ name }}',('hello','ps'):'{{ name }}',('bye','en'):'Bye'})
    assert c.render_batch([('hello','en',{'name':'A'}),('bye','ps',{})])==('Hello A','Bye')

def test_render_with_locale():
    c=NotificationCatalog({('hello','en'):'Hello {{ name }}',('hello','ps'):'{{ name }}',('bye','en'):'Bye'})
    assert c.render_with_locale('bye','ps',{})=={'locale':'en','text':'Bye'}

def test_source_digest():
    c=NotificationCatalog({('hello','en'):'Hello {{ name }}',('hello','ps'):'{{ name }}',('bye','en'):'Bye'})
    assert len(c.source_digest('hello','ps'))==64

def test_require_complete():
    c=NotificationCatalog({('hello','en'):'Hello {{ name }}',('hello','ps'):'{{ name }}',('bye','en'):'Bye'})
    assert c.require_complete('en')['present']==2
