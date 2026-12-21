from pyweb.inertia_validation_error_bag_adapter import validation_messages, validation_bag, exception_bag, prefix_fields, rename_fields, replace_bag, remove_bag, translate_bag, error_props, bag_changes

def test_validation_messages():
    assert validation_messages({'email':['Required','Invalid']})=={'email':'Required'}


def test_validation_bag():
    assert validation_bag({'a':['Required']})=={'default':{'a':'Required'}}


def test_exception_bag():
    assert exception_bag(__import__('pyweb.validation',fromlist=['ValidationError']).ValidationError({'a':['Required']}))=={'default':{'a':'Required'}}


def test_prefix_fields():
    assert prefix_fields({'a':'Invalid'},'form')=={'form.a':'Invalid'}


def test_rename_fields():
    assert rename_fields({'a':'Invalid'},{'a':'b'})=={'b':'Invalid'}


def test_replace_bag():
    assert replace_bag({'a':{'x':'old'}},'a',{'x':'new'})=={'a':{'x':'new'}}


def test_remove_bag():
    assert remove_bag({'a':{'x':'old'}},'a')=={}


def test_translate_bag():
    assert translate_bag({'a':'invalid'},str.upper)=={'a':'INVALID'}


def test_error_props():
    assert error_props({'a':{'x':'error'}},selected='a')=={'errors':{'x':'error'}}


def test_bag_changes():
    assert bag_changes({'a':{'x':'old'}},{'a':{'x':'new'}})['changed']==('a',)
