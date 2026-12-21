from pyweb.form_urlencoded import FormData as F
from pyweb.validation import Validator
import pytest

def test_has():
    assert F('a=1').has('a') is True

def test_count():
    assert F('a=1&a=2').count('a') == 2

def test_duplicates():
    assert F('a=1&a=2&b=3').duplicates() == ('a',)

def test_missing():
    assert F('a=1').missing('a','b') == ('b',)

def test_reject_unknown():
    assert F('a=1').reject_unknown('a').require('a') == '1'

def test_filled():
    assert F('a=+').filled('a') is False

def test_integer():
    assert F('a=-12').integer('a') == -12

def test_boolean():
    assert F('a=off').boolean('a') is False

def test_choice():
    assert F('a=red').choice('a',['red','blue']) == 'red'

def test_validated():
    assert F('a=red').validated(Validator({'a':'required|string'})) == {'a':'red'}

def test_duplicate_scalar_rejected():
    with pytest.raises(ValueError): F('a=1&a=2').integer('a')
    with pytest.raises(ValueError): F('a=1&b=2').reject_unknown('a')
