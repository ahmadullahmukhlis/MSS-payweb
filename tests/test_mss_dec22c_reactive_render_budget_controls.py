from pyweb import reactive_rendered_html_limit as m
import pytest
class Template:
    def render(self,**data):return data['html']

def test_validate_html_budget():
    assert m.validate_html_budget(10)==10

def test_html_byte_size():
    assert m.html_byte_size('é')==2

def test_require_html_budget():
    assert m.require_html_budget('ok',2)=='ok'

def test_html_budget_report():
    assert m.html_budget_report('é',1)['exceeded']

def test_render_checked():
    assert m.render_checked(Template(),{'html':'ok'},maximum=2)=='ok'

def test_render_checked_chunks():
    assert m.render_checked_chunks(['a','é'],maximum=3)=='aé'

def test_render_generator_checked():
    assert m.render_generator_checked(type('T',(),{'generate':lambda self,**kw:iter(['a','b'])})(),{},maximum=2)=='ab'

def test_render_digest():
    assert len(m.render_digest('a',maximum=1))==64

def test_render_budget_policy():
    assert m.render_budget_policy(100,{'a':10})['overrides']['a']==10

def test_render_named_checked():
    assert m.render_named_checked('a',Template(),{'html':'ok'},m.render_budget_policy(10,{'a':2}))=='ok'

