from io import BytesIO
import pytest
from pyweb.lsp_server import send,read_message,serve

def test_complete_editor_session(tmp_path):
    uri=(tmp_path/"app.py").as_uri()
    stream=BytesIO()
    for message in [
        {"id":1,"method":"initialize"},
        {"method":"textDocument/didOpen","params":{"textDocument":{"uri":uri,"text":'@app.get("/orders")\ndef orders():pass'}}},
        {"id":2,"method":"textDocument/completion","params":{"textDocument":{"uri":uri}}},
        {"method":"textDocument/didClose","params":{"textDocument":{"uri":uri}}},
        {"id":3,"method":"shutdown"},{"method":"exit"}]:
        send(stream,{"jsonrpc":"2.0",**message})
    stream.seek(0);output=BytesIO()
    assert serve(tmp_path,stream,output)==0
    output.seek(0)
    assert read_message(output)["result"]["capabilities"]["textDocumentSync"]["change"]==1
    assert read_message(output)["method"]=="textDocument/publishDiagnostics"
    assert read_message(output)["result"]["items"][0]["label"]=="/orders"
    assert read_message(output)["params"]["diagnostics"]==[]
    assert read_message(output)["result"] is None
    assert read_message(output) is None

def test_reject_oversized_or_ambiguous_frame():
    for raw in (b"Content-Length: 99999999\r\n\r\n",b"Content-Length: 1\r\nContent-Length: 2\r\n\r\n{}",b"Content-Length: 3\r\n\r\n{}"):
        with pytest.raises(ValueError):read_message(BytesIO(raw))
