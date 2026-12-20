import pytest
from pyweb.notification_template_catalog import NotificationCatalog
from pyweb.notification_template_context_contract import ContextField, render_checked
def run(context,**kw):
    fields=kw.pop('fields',{'name':ContextField()})
    return render_checked(NotificationCatalog({('welcome','en'):'Hi {{ name }}'}),'welcome','en',context,fields,**kw)

def test_valid_context():
    assert run({'name':'A'})=='Hi A'

def test_html_escaping():
    assert run({'name':'<b>'})=='Hi &lt;b&gt;'

def test_required_context():
    with pytest.raises(ValueError): run({})

def test_unknown_context():
    with pytest.raises(ValueError): run({'name':'A','secret':'x'})

def test_strict_type():
    with pytest.raises(ValueError): run({'name':1})

def test_optional_field():
    assert run({'name':'A'},fields={'name':ContextField(),'extra':ContextField(required=False)})=='Hi A'

def test_utf8_limit():
    with pytest.raises(ValueError): run({'name':'é'},fields={'name':ContextField(max_bytes=1)})

def test_output_limit():
    with pytest.raises(ValueError): run({'name':'abc'},max_output_bytes=3)

def test_nonfinite():
    with pytest.raises(ValueError): run({'name':float('nan')},fields={'name':ContextField(float)})

def test_boolean_not_integer():
    with pytest.raises(ValueError): run({'name':True},fields={'name':ContextField(int)})
