from pyweb.services import Views

def test_exists():
    from jinja2 import DictLoader
    v=Views('.')
    v.env.loader=DictLoader({'a.html':'Hello {{ name }}','b.html':'<b>{{ name }}</b>'})
    assert v.exists('a.html') and not v.exists('x.html')

def test_render_text():
    from jinja2 import DictLoader
    v=Views('.')
    v.env.loader=DictLoader({'a.html':'Hello {{ name }}','b.html':'<b>{{ name }}</b>'})
    assert v.render_text('a.html',name='A')=='Hello A'

def test_render_first():
    from jinja2 import DictLoader
    v=Views('.')
    v.env.loader=DictLoader({'a.html':'Hello {{ name }}','b.html':'<b>{{ name }}</b>'})
    assert v.render_first(['x.html','a.html'],name='A').body==b'Hello A'

def test_templates():
    from jinja2 import DictLoader
    v=Views('.')
    v.env.loader=DictLoader({'a.html':'Hello {{ name }}','b.html':'<b>{{ name }}</b>'})
    assert v.templates(extension='.html')==('a.html','b.html')

def test_render_many():
    from jinja2 import DictLoader
    v=Views('.')
    v.env.loader=DictLoader({'a.html':'Hello {{ name }}','b.html':'<b>{{ name }}</b>'})
    assert v.render_many(['a.html'],name='A')=={'a.html':'Hello A'}

def test_variables():
    from jinja2 import DictLoader
    v=Views('.')
    v.env.loader=DictLoader({'a.html':'Hello {{ name }}','b.html':'<b>{{ name }}</b>'})
    assert v.variables('a.html')==('name',)

def test_missing_variables():
    from jinja2 import DictLoader
    v=Views('.')
    v.env.loader=DictLoader({'a.html':'Hello {{ name }}','b.html':'<b>{{ name }}</b>'})
    assert v.missing_variables('a.html',{})==('name',)

def test_render_strict():
    from jinja2 import DictLoader
    v=Views('.')
    v.env.loader=DictLoader({'a.html':'Hello {{ name }}','b.html':'<b>{{ name }}</b>'})
    assert v.render_strict('a.html',name='A')=='Hello A'

def test_render_bounded():
    from jinja2 import DictLoader
    v=Views('.')
    v.env.loader=DictLoader({'a.html':'Hello {{ name }}','b.html':'<b>{{ name }}</b>'})
    assert v.render_bounded('a.html',name='A',max_bytes=20).body==b'Hello A'

def test_render_private():
    from jinja2 import DictLoader
    v=Views('.')
    v.env.loader=DictLoader({'a.html':'Hello {{ name }}','b.html':'<b>{{ name }}</b>'})
    assert v.render_private('a.html',name='A').headers['cache-control']=='private, no-store'
