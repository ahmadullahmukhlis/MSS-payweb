from pyweb.stringable import Stringable

def test_starts_with():
    assert Stringable('abc').starts_with(('x','a')) is True

def test_ends_with():
    assert Stringable('abc').ends_with('c') is True

def test_contains_all():
    assert Stringable('abc').contains_all(['a','c']) is True

def test_is_match():
    assert Stringable('abc').is_match('a*') is True

def test_word_count():
    assert Stringable('hello world').word_count() == 2

def test_is_ascii():
    assert Stringable('é').is_ascii() is False

def test_length():
    assert Stringable('é').length() == 1

def test_byte_length():
    assert Stringable('é').byte_length() == 2

def test_ascii_fold():
    assert str(Stringable('café').ascii_fold()) == 'cafe'

def test_headline():
    assert str(Stringable('user_id').headline()) == 'User Id'
