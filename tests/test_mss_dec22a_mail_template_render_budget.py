from pyweb import mail_template_context as m
import pytest
schema={'required':['name'],'optional':[],'defaults':{}}
templates={'welcome':{'subject':'Hi {name}','body':'Hello {name}','schema':schema}}
values={'name':'A'}

def test_template_required_fields():
    assert m.template_required_fields(templates,'welcome')==('name',)

def test_template_render_manifest():
    assert m.template_render_manifest(templates,'welcome',values)['subject_bytes']==4

def test_template_render_checked():
    assert m.template_render_checked(templates,'welcome',values,expected_sha256=m.template_render_manifest(templates,'welcome',values)['sha256'])['subject']=='Hi A'

def test_template_render_authorized():
    assert m.template_render_authorized(templates,'welcome',values,actor='a',authorize=lambda *v:True)['subject']=='Hi A'

def test_template_batch_preflight():
    assert len(m.template_batch_preflight(templates,[('welcome',values)]))==1

def test_template_batch_authorized():
    assert len(m.template_batch_authorized(templates,[('welcome',values)],actor='a',authorize=lambda *v:True))==1

def test_template_batch_report():
    assert m.template_batch_report(templates,[('welcome',values)])['body_bytes']==7

def test_template_require_names():
    assert tuple(m.template_require_names(templates,['welcome']))==('welcome',)

def test_template_registry_digest():
    assert len(m.template_registry_digest(templates))==64

def test_template_require_registry_digest():
    assert 'welcome' in m.template_require_registry_digest(templates,m.template_registry_digest(templates))

def test_render_denied():
    with pytest.raises(PermissionError): m.template_render_authorized(templates,'welcome',values,actor='a',authorize=lambda *v:False)
