from pyweb.pagination_links import cursor_url,without_cursor_query,cursor_query_value,cursor_navigation,cursor_metadata,cursor_resource,cursor_link_header,page_size_query_value,compact_numbered_links,page_size_url

def test_cursor_url():
    assert cursor_url('/items?cursor=old&x=1','a+b')=='/items?x=1&cursor=a%2Bb'

def test_without_cursor_query():
    assert without_cursor_query('/items?cursor=a&x=1')=='/items?x=1'

def test_cursor_query_value():
    assert cursor_query_value([('cursor','abc')])=='abc'

def test_cursor_navigation():
    assert cursor_navigation('/items',next_cursor='abc')['next']=='/items?cursor=abc'

def test_cursor_metadata():
    assert cursor_metadata(20,next_cursor='abc')['has_more']

def test_cursor_resource():
    assert cursor_resource([1],2,'/items',str)['data']==['1']

def test_cursor_link_header():
    assert 'rel="next"' in cursor_link_header('/items',next_cursor='abc')

def test_page_size_query_value():
    assert page_size_query_value([('per_page','25')])==25

def test_compact_numbered_links():
    assert compact_numbered_links('/items',5,10,0)[1] is None

def test_page_size_url():
    assert page_size_url('/items?page=8',25)=='/items?per_page=25'
