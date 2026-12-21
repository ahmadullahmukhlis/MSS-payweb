from pyweb.blade_components import Components

def test_has():
    c=Components()
    c.register('badge','{{ text }}',props=('text',))
    assert c.has('badge')

def test_names():
    c=Components()
    c.register('badge','{{ text }}',props=('text',))
    assert c.names()==('badge',)

def test_forget():
    c=Components()
    c.register('badge','{{ text }}',props=('text',))
    assert c.forget('badge') and not c.has('badge')

def test_clear():
    c=Components()
    c.register('badge','{{ text }}',props=('text',))
    assert c.clear()==1

def test_interface():
    c=Components()
    c.register('badge','{{ text }}',props=('text',))
    assert c.interface('badge')=={'props':('text',),'slots':()}

def test_catalog():
    c=Components()
    c.register('badge','{{ text }}',props=('text',))
    assert 'badge' in c.catalog()

def test_render_if():
    c=Components()
    c.register('badge','{{ text }}',props=('text',))
    assert c.render_if(False,'badge')==''

def test_render_many():
    c=Components()
    c.register('badge','{{ text }}',props=('text',))
    assert c.render_many('badge',[{'text':'A'},{'text':'B'}])==('A','B')

def test_register_if_missing():
    c=Components()
    c.register('badge','{{ text }}',props=('text',))
    assert not c.register_if_missing('badge','x')

def test_render_with_attributes():
    c=Components()
    c.register('badge','{{ text }}',props=('text',))
    assert c.render_with_attributes('badge',__import__('pyweb.blade_components',fromlist=['AttributeBag']).AttributeBag(),props={'text':'A'})=='A'
