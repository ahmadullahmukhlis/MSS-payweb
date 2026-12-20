import pytest
from jinja2 import UndefinedError
from pyweb.notification_template_catalog import NotificationCatalog
def catalog(): return NotificationCatalog({('receipt','en'):'Hello {{ name }}',('receipt','ps'):'PS {{ name }}'})

def test_exact_locale():
    assert catalog().render('receipt','ps',{'name':'A'})=='PS A'

def test_fallback():
    assert catalog().render('receipt','ar',{'name':'A'})=='Hello A'

def test_escape():
    assert catalog().render('receipt','en',{'name':'<b>'})=='Hello &lt;b&gt;'

def test_undefined():
    with pytest.raises(UndefinedError): catalog().render('receipt','en',{})

def test_unknown():
    with pytest.raises(KeyError): catalog().render('missing','en',{})

def test_output_limit():
    with pytest.raises(ValueError): catalog().render('receipt','en',{'name':'A'},max_output=3)

def test_exact_limit():
    assert catalog().render('receipt','en',{'name':'A'},max_output=7)=='Hello A'

def test_invalid_template_key():
    with pytest.raises(ValueError): NotificationCatalog({'receipt':'text'})

def test_invalid_fallback():
    with pytest.raises(ValueError): NotificationCatalog({},fallback='')

def test_invalid_context():
    with pytest.raises(ValueError): catalog().render('receipt','en',{1:'x'})
