from pyweb.inertia_head import PageHead

def test_with_title():
    h=PageHead(title='Hello',description='World',module_preloads=('/app.js',))
    assert h.with_title('New').title=='New'

def test_with_description():
    h=PageHead(title='Hello',description='World',module_preloads=('/app.js',))
    assert h.with_description('New').description=='New'

def test_with_preloads():
    h=PageHead(title='Hello',description='World',module_preloads=('/app.js',))
    assert h.with_preloads(['/b.js']).module_preloads==('/b.js',)

def test_append_preloads():
    h=PageHead(title='Hello',description='World',module_preloads=('/app.js',))
    assert h.append_preloads('/b.js').module_preloads==('/app.js','/b.js')

def test_without_preloads():
    h=PageHead(title='Hello',description='World',module_preloads=('/app.js',))
    assert h.without_preloads().module_preloads==()

def test_as_dict():
    h=PageHead(title='Hello',description='World',module_preloads=('/app.js',))
    assert h.as_dict()['title']=='Hello'

def test_from_dict():
    h=PageHead(title='Hello',description='World',module_preloads=('/app.js',))
    assert PageHead.from_dict(h.as_dict())==h

def test_merge():
    h=PageHead(title='Hello',description='World',module_preloads=('/app.js',))
    assert h.merge(PageHead(title='New')).title=='New'

def test_is_empty():
    h=PageHead(title='Hello',description='World',module_preloads=('/app.js',))
    assert not h.is_empty() and PageHead().is_empty()

def test_render_bytes():
    h=PageHead(title='Hello',description='World',module_preloads=('/app.js',))
    assert b'Hello' in h.render_bytes()
