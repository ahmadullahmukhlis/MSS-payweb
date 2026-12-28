import pytest
from jinja2 import UndefinedError
from pyweb.notification_template_localization import LocalizedNotifications
def renderer(**kw):return LocalizedNotifications({'en':{'hi':'Hello {{ name }}'},'fr':{'hi':'Bonjour {{ name }}'},'fr-ca':{'hi':'Salut {{ name }}'}},**kw)

def test_exact():
    assert renderer().render('fr-ca','hi',{'name':'A'})=='Salut A'

def test_normalize():
    assert renderer().render('FR_CA','hi',{'name':'A'})=='Salut A'

def test_parent():
    assert renderer().render('fr-be','hi',{'name':'A'})=='Bonjour A'

def test_fallback():
    assert renderer().render('ps','hi',{'name':'A'})=='Hello A'

def test_escape():
    assert renderer(autoescape=True).render('en','hi',{'name':'<b>'})=='Hello &lt;b&gt;'

def test_plain():
    assert renderer(autoescape=False).render('en','hi',{'name':'<b>'})=='Hello <b>'

def test_undefined():
    with pytest.raises(UndefinedError):renderer().render('en','hi',{})

def test_budget():
    with pytest.raises(ValueError):renderer().render('en','hi',{'name':'A'},max_output=2)

def test_duplicate_locale():
    with pytest.raises(ValueError):LocalizedNotifications({'en':{},'EN':{}})

def test_unknown_template():
    with pytest.raises(KeyError):renderer().render('en','missing',{})


def test_default_escape_and_locale_clone():
    catalog=renderer()
    value='<img src=x onerror=alert(1)>'
    expected='Hello &lt;img src=x onerror=alert(1)&gt;'
    assert catalog.render('en','hi',{'name':value})==expected
    assert catalog.with_locale('es',{'hi':'Hola {{ name }}'}).render('en','hi',{'name':value})==expected


def test_localized_templates_deny_private_attributes_and_mutation():
    from jinja2.exceptions import SecurityError
    catalog=LocalizedNotifications({'en':{'private':'{{ value.__class__ }}', 'mutate':'{{ value.append(1) }}'}})
    values=[]
    with pytest.raises(SecurityError):catalog.render('en','private',{'value':values})
    with pytest.raises(SecurityError):catalog.render('en','mutate',{'value':values})
    assert values==[]
