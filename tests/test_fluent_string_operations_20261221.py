import pytest
from pyweb.stringable import Stringable

@pytest.mark.parametrize(('value', 'method', 'args', 'expected'), [
    ('a/b/c', 'before_last', ('/',), 'a/b'),
    ('a/b/c', 'after_last', ('/',), 'c'),
    ('aba', 'replace_first', ('a', 'x'), 'xba'),
    ('aba', 'replace_last', ('a', 'x'), 'abx'),
    ('a-b_c', 'remove', (('-', '_'),), 'abc'),
    ('abc', 'wrap', ('[', ']'), '[abc]'),
    ('[abc]', 'unwrap', ('[', ']'), 'abc'),
    ('e\u0301', 'normalize', (), 'é'),
    ('aéz', 'truncate_bytes', (2,), 'a'),
    ('one two three', 'word_limit', (2,), 'one two…'),
])
def test_fluent_transformation(value, method, args, expected):
    original = Stringable(value)
    result = getattr(original, method)(*args)
    assert isinstance(result, Stringable)
    assert str(result) == expected
    assert str(original) == value

def test_chain():
    assert str(Stringable('  a/b/c ').trim().after_last('/').wrap('[' , ']')) == '[c]'

def test_invalid_options():
    with pytest.raises(ValueError):
        Stringable('x').normalize('invalid')
    with pytest.raises(ValueError):
        Stringable('x').truncate_bytes(-1)
    with pytest.raises(ValueError):
        Stringable('x').word_limit(-1)
