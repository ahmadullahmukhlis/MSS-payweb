from pyweb.head import Head

def test_with_title():
    head=Head()
    assert '<title>Test</title>' in head.with_title('Test').render()

def test_with_description():
    head=Head()
    assert 'content="Test"' in head.with_description('Test').render()

def test_with_canonical():
    head=Head()
    assert 'rel="canonical"' in head.with_canonical('https://example.test/').render()

def test_no_index():
    head=Head()
    assert 'noindex, nofollow' in head.no_index().render()

def test_with_open_graph():
    head=Head()
    assert 'og:title' in head.with_open_graph('title','Test').render()

def test_with_twitter():
    head=Head()
    assert 'twitter:card' in head.with_twitter('card','summary').render()

def test_with_alternate():
    head=Head()
    assert 'hreflang="ps"' in head.with_alternate('ps','https://example.test/ps').render()

def test_with_structured_data():
    head=Head()
    assert 'application/ld+json' in head.with_structured_data({'name':'Test'}).render()

def test_with_preload():
    head=Head()
    assert 'rel="preload"' in head.with_preload('https://example.test/app.js','script').render()

def test_with_preconnect():
    head=Head()
    assert 'rel="preconnect"' in head.with_preconnect('https://example.test').render()
