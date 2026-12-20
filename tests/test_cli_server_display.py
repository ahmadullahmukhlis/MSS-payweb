from io import StringIO
from pyweb.cli_server_display import server_url, show_server_start

def test_urls():
    assert server_url("0.0.0.0",8000)=="http://127.0.0.1:8000"
    assert server_url("::",8000)=="http://[::1]:8000"
    assert server_url("localhost",9000)=="http://localhost:9000"
    assert server_url("[::1]",8000)=="http://[::1]:8000"

def test_start_summary():
    stream=StringIO()
    show_server_start("0.0.0.0",8000,reload=True,frontend=True,stream=stream,color_mode=False)
    result=stream.getvalue()
    assert "http://127.0.0.1:8000" in result
    assert "all interfaces" in result
    assert "Enabled" in result
    assert "Requested (npm dev)" in result
    assert "Waiting for server startup" in result
    assert "\x1b[" not in result

def test_dynamic_port():
    stream=StringIO()
    show_server_start("127.0.0.1",0,stream=stream,color_mode=False)
    assert "Assigned by operating system" in stream.getvalue()

def test_cli_serve(tmp_path,monkeypatch,capsys):
    import uvicorn
    from pyweb.cli import main
    monkeypatch.chdir(tmp_path)
    (tmp_path/"main.py").write_text("")
    calls=[]
    monkeypatch.setattr(uvicorn,"run",lambda *args,**kwargs:calls.append((args,kwargs)))
    assert main(["serve","--port","9000"])==0
    assert calls[0][1]["port"]==9000
    assert "Starting server" in capsys.readouterr().out
    assert main(["serve","--no-banner"])==0
    assert "Starting server" not in capsys.readouterr().out
