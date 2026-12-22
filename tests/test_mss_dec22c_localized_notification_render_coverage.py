from pyweb import notification_template_localization as m
import pytest
c=m.LocalizedNotifications({'en':{'hello':'Hi {{ name }}'},'fr':{'hello':'Salut {{ name }}'}})

def test_localized_exact_template():
    assert m.localized_exact_template(c,'fr','hello')=='Salut {{ name }}'

def test_localized_render_exact():
    assert m.localized_render_exact(c,'fr','hello',{'name':'A'})=='Salut A'

def test_localized_context_for():
    assert m.localized_context_for(c,'en','hello',{'name':'A','secret':'x'})=={'name':'A'}

def test_localized_render_projected():
    assert m.localized_render_projected(c,'fr','hello',{'name':'A','secret':'x'})=='Salut A'

def test_localized_render_inventory():
    assert m.localized_render_inventory(c,['en','fr'],'hello',{'name':'A'})['fr']=='Salut A'

def test_localized_template_coverage():
    assert m.localized_template_coverage(c,['hello'],['en','fr'])=={'en':(),'fr':()}

def test_localized_require_coverage():
    assert m.localized_require_coverage(c,['hello'],['fr'])=={'fr':()}

def test_localized_render_comparison():
    assert m.localized_render_comparison(c,['en'],'hello',{'name':'A'})['en']['bytes']==4

def test_localized_render_with_validators():
    assert m.localized_render_with_validators(c,'en','hello',{'name':'A'},{'name':lambda v:bool(v)})=='Hi A'

def test_localized_render_authorized():
    assert m.localized_render_authorized(c,'en','hello',{'name':'A'},actor=1,authorize=lambda *v:True)=='Hi A'

