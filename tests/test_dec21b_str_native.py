from pyweb.strings import Str

def test_contains_all():
    assert Str.contains_all('abc', ['a', 'c']) == True

def test_replace_first():
    assert Str.replace_first('abab', 'ab', 'x') == 'xab'

def test_replace_last():
    assert Str.replace_last('abab', 'ab', 'x') == 'abx'

def test_remove():
    assert Str.remove('abcabc', ['a', 'c']) == 'bb'

def test_unwrap():
    assert Str.unwrap('[abc]', '[', ']') == 'abc'

def test_wrap():
    assert Str.wrap('abc', '<', '>') == '<abc>'

def test_is_match():
    assert Str.is_match('api.v1.users', 'api.*') == True

def test_word_limit():
    assert Str.word_limit('one two three', 2) == 'one two…'

def test_excerpt():
    assert Str.excerpt('abcdefghi', 'def', 1) == '…cdefg…'

def test_mask():
    assert Str.mask('123456', '*', 2, 2) == '12**56'

