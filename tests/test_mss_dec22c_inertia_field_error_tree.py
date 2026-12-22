from pyweb import inertia_validation_error_bag_adapter as m
import pytest
errors={'user.name':'Required','user.email':'Invalid','items.0.id':'Required'}

def test_error_path_segments():
    assert m.error_path_segments('user.name')==('user','name')

def test_error_tree():
    assert m.error_tree(errors)['user']['name']=='Required'

def test_flatten_error_tree():
    assert m.flatten_error_tree(m.error_tree(errors))==errors

def test_errors_under():
    assert m.errors_under(errors,'user')=={'name':'Required','email':'Invalid'}

def test_error_group_prefixes():
    assert tuple(m.error_group_prefixes(errors))==('user','items')

def test_error_clear_subtree():
    assert m.error_clear_subtree(errors,'user')=={'items.0.id':'Required'}

def test_error_replace_subtree():
    assert m.error_replace_subtree(errors,'user',{'name':'New'})['user.name']=='New'

def test_error_field_changes():
    assert m.error_field_changes(errors,{'user.name':'New'})['changed']==('user.name',)

def test_error_tree_bags():
    assert m.error_tree_bags({'form':errors})['form']['user']['name']=='Required'

def test_error_bag_subtree_props():
    assert m.error_bag_subtree_props({'form':errors},'form','user')['errors']['email']=='Invalid'
