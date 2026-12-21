from pyweb.strings import Str

def test_normalize():
    assert Str.normalize('e\u0301')=='é'

def test_ascii_fold():
    assert Str.ascii_fold('café')=='cafe'

def test_is_ascii():
    assert Str.is_ascii('abc') and not Str.is_ascii('é')

def test_words():
    assert Str.words('HelloWorld')==('Hello','World')

def test_word_count():
    assert Str.word_count('hello_world')==2

def test_headline():
    assert Str.headline('helloWorld')=='Hello World'

def test_ucfirst():
    assert Str.ucfirst('hello')=='Hello'

def test_lcfirst():
    assert Str.lcfirst('Hello')=='hello'

def test_match_all():
    assert Str.match_all('a1b2',r'\d')==('1','2')

def test_truncate_bytes():
    assert Str.truncate_bytes('éé',3)=='é'
