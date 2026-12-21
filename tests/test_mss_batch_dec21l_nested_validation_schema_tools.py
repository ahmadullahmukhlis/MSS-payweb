from pyweb.nested_validation import NestedValidator, Object, Field
import pytest

v=NestedValidator(Object({'name':Field('string',required=True),'extra':Field('string',required=False,nullable=True)}))

def test_describe_path():
    assert v.describe_path('name')['kind'] == 'field'

def test_object_paths():
    assert v.object_paths() == ('',)

def test_array_paths():
    assert v.array_paths() == ()

def test_optional_paths():
    assert v.optional_paths() == ('extra',)

def test_path_count():
    assert v.path_count() == 2

def test_unknown_paths():
    assert v.unknown_paths(['name','unknown']) == ('unknown',)

def test_child_paths():
    assert v.child_paths() == ('name','extra')

def test_error_paths():
    assert v.error_paths({}) == ('name',)

def test_error_count():
    assert v.error_count({}) == 1

def test_first_error():
    assert v.first_error({}) == 'Field is required.'
