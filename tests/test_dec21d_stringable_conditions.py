from pyweb.stringable import Stringable

def test_lower():
    s=Stringable('Hello World')
    assert str(s.lower())=='hello world'

def test_upper():
    s=Stringable('Hello World')
    assert str(s.upper())=='HELLO WORLD'

def test_trim():
    s=Stringable('Hello World')
    assert str(Stringable(' x ').trim())=='x'

def test_before():
    s=Stringable('Hello World')
    assert str(s.before(' '))=='Hello'

def test_after():
    s=Stringable('Hello World')
    assert str(s.after(' '))=='World'

def test_between():
    s=Stringable('Hello World')
    assert str(Stringable('[x]').between('[',']'))=='x'

def test_mask():
    s=Stringable('Hello World')
    assert str(s.mask('*',0,5))=='***** World'

def test_split():
    s=Stringable('Hello World')
    assert [str(v) for v in s.split()]==['Hello','World']

def test_contains():
    s=Stringable('Hello World')
    assert s.contains(['Other','World'])

def test_when():
    s=Stringable('Hello World')
    assert str(s.when(True,lambda x:x.upper()))=='HELLO WORLD'
