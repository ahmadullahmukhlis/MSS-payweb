import pytest
from pyweb import blade_components as m
from markupsafe import Markup

def test_class_tokens():
    assert m.class_tokens('a b a')==('a','b')

def test_conditional_classes():
    assert m.conditional_classes({'a':True,'b':False,'a c':True})=='a c'

def test_bag_classes():
    assert m.bag_classes(m.AttributeBag({'class':'a'}),{'b':True}).get('class')=='a b'

def test_bag_remove_classes():
    assert m.bag_remove_classes(m.AttributeBag({'class':'a b'}),'a').get('class')=='b'

def test_bag_data():
    assert m.bag_data(m.AttributeBag(),{'count':2}).get('data-count')=='2'

def test_bag_aria():
    assert m.bag_aria(m.AttributeBag(),{'hidden':True}).get('aria-hidden')=='true'

def test_bag_without_empty():
    assert m.bag_without_empty(m.AttributeBag({'title':'','id':'x'})).all()=={'id':'x'}

def test_bag_merge_many():
    assert m.bag_merge_many(m.AttributeBag({'class':'a'}),m.AttributeBag({'class':'b'})).get('class')=='a b'

def test_render_fragment():
    c=m.Components();c.register('Text','{{ value }}',props=['value']);assert m.render_fragment(c,[('Text',{'props':{'value':'<x>'}})])==Markup('&lt;x&gt;')

def test_render_component_slot():
    c=m.Components();c.register('Box','<div>{{ slots.body }}</div>',slots=['body']);c.register('Text','{{ value }}',props=['value']);assert m.render_component_slot(c,'Box','body','Text',child_options={'props':{'value':'<x>'}})=='<div>&lt;x&gt;</div>'
