import pytest
from pyweb.filesystem_paths import *

def test_normalize_relative():
    assert normalize_relative('a//b')=='a/b'

def test_filename():
    assert filename('a/b.txt')=='b.txt'

def test_stem():
    assert stem('a/b.txt')=='b'

def test_suffix():
    assert suffix('a.TXT')=='.txt'

def test_parent_path():
    assert parent_path('a/b.txt')=='a'

def test_join_relative():
    assert join_relative('a','b')=='a/b'

def test_replace_extension():
    assert replace_extension('a.txt','.csv')=='a.csv'

def test_has_extension():
    assert has_extension('a.TXT',['.txt'])

def test_guessed_media_type():
    assert guessed_media_type('a.txt')=='text/plain'

def test_is_hidden():
    assert is_hidden('a/.b')

def test_relative_depth():
    assert relative_depth('a/b')==2

def test_resolve_under():
    assert resolve_under('/tmp','a')==Path('/tmp/a').resolve()
