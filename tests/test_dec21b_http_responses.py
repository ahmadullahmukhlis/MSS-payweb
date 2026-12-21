from pyweb.http import abort_if, abort_unless, json_response, text_response, html_response, no_content, created, accepted, stream_response, download_response

def test_abort_if():
    assert abort_if(False,400) == None

def test_abort_unless():
    assert abort_unless(True,400) == None

def test_json_response():
    assert json_response({'ok':True}).body == b'{"ok":true}'

def test_text_response():
    assert text_response('hello').media_type == 'text/plain'

def test_html_response():
    assert html_response('<p>ok</p>').media_type == 'text/html'

def test_no_content():
    assert no_content().status_code == 204

def test_created():
    assert created({'id':1},location='/items/1').headers['location'] == '/items/1'

def test_accepted():
    assert accepted({'queued':True}).status_code == 202

def test_stream_response():
    assert stream_response(iter([b'hi'])).media_type == 'application/octet-stream'

def test_download_response():
    assert download_response('/tmp/example.txt',filename='example.txt').headers['content-disposition'] == 'attachment; filename="example.txt"'
