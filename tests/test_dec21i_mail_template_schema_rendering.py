from pyweb.mail_template_context import context_schema, context_apply_schema, context_schema_errors, context_checked, context_template_fields, context_render_text, context_render_html, context_render_subject, context_render_message, context_renderer

def test_context_schema():
    s={'required':('name',),'optional':(),'defaults':{}}
    assert context_schema(required=['name'])['required']==('name',)


def test_context_apply_schema():
    s={'required':('name',),'optional':(),'defaults':{}}
    assert context_apply_schema({'name':'Ali'},s)=={'name':'Ali'}


def test_context_schema_errors():
    s={'required':('name',),'optional':(),'defaults':{}}
    assert context_schema_errors({},s)['missing']==('name',)


def test_context_checked():
    s={'required':('name',),'optional':(),'defaults':{}}
    assert context_checked({'name':'Ali'},s,{'name':lambda v:isinstance(v,str)})=={'name':'Ali'}


def test_context_template_fields():
    s={'required':('name',),'optional':(),'defaults':{}}
    assert context_template_fields('Hello {name}')==('name',)


def test_context_render_text():
    s={'required':('name',),'optional':(),'defaults':{}}
    assert context_render_text('Hello {name}',{'name':'Ali'})=='Hello Ali'


def test_context_render_html():
    s={'required':('name',),'optional':(),'defaults':{}}
    assert context_render_html('<p>{name}</p>',{'name':'<x>'})=='<p>&lt;x&gt;</p>'


def test_context_render_subject():
    s={'required':('name',),'optional':(),'defaults':{}}
    assert context_render_subject('Hello {name}',{'name':'Ali'})=='Hello Ali'


def test_context_render_message():
    s={'required':('name',),'optional':(),'defaults':{}}
    assert context_render_message('Hello','{name}',{'name':'Ali'})=={'subject':'Hello','body':'Ali'}


def test_context_renderer():
    s={'required':('name',),'optional':(),'defaults':{}}
    assert context_renderer(s,subject='Hi',body='{name}')({'name':'Ali'})['body']=='Ali'
