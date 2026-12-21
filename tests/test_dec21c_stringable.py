from pyweb.stringable import Stringable
def test_snake():
    assert str(Stringable('HelloWorld').snake())=='hello_world'
def test_kebab():
    assert str(Stringable('HelloWorld').kebab())=='hello-world'
def test_studly():
    assert str(Stringable('hello world').studly())=='HelloWorld'
def test_camel():
    assert str(Stringable('hello world').camel())=='helloWorld'
def test_slug():
    assert str(Stringable('Hello World').slug())=='hello-world'
def test_squish():
    assert str(Stringable(' a  b ').squish())=='a b'
def test_append():
    assert str(Stringable('a').append('b','c'))=='abc'
def test_prepend():
    assert str(Stringable('c').prepend('a','b'))=='abc'
def test_replace():
    assert str(Stringable('aaaa').replace('a','b',count=2))=='bbaa'
def test_limit():
    assert str(Stringable('hello').limit(3))=='hel…'
def test_chaining():
    source=Stringable('Hello World')
    assert str(source.snake().prepend('api_'))=='api_hello_world'
    assert str(source)=='Hello World'
