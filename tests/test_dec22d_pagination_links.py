from pyweb.pagination_links import *

def test_feature_1():
    assert trusted_page_base('https://example.test/items?q=a','https://example.test','/items')=='https://example.test/items'

def test_feature_2():
    assert trusted_page_pairs('https://example.test/items?q=a',('q',))==(('q','a'),)

def test_feature_3():
    assert trusted_page_query('https://example.test/items?q=a','https://example.test','/items',('q',))[1]=={'q':'a'}

def test_feature_4():
    assert trusted_page_link('https://example.test/items?q=a','https://example.test','/items',('q',),2).endswith('?q=a&page=2')

def test_feature_5():
    assert trusted_cursor_link('https://example.test/items?q=a','https://example.test','/items',('q',),'abc').endswith('?q=a&cursor=abc')

def test_feature_6():
    assert trusted_page_navigation('https://example.test/items','https://example.test','/items',(),1,3,2)['next'].endswith('page=2')

def test_feature_7():
    assert trusted_cursor_navigation('https://example.test/items','https://example.test','/items',(),next_cursor='a')['next'].endswith('cursor=a')

def test_feature_8():
    assert trusted_page_filter_key('https://example.test/items?page=2&q=a','https://example.test','/items',('q',))[1]==(('q','a'),)

def test_feature_9():
    assert trusted_page_same_filters('https://example.test/items?page=1','https://example.test/items?page=2','https://example.test','/items',())

def test_feature_10():
    assert 'rel="next"' in trusted_page_link_header('https://example.test/items','https://example.test','/items',(),1,3,2)
