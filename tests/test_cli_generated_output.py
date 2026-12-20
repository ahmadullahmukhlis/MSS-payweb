import json
from io import StringIO
from pyweb.cli_generated_output import show_generated
from pyweb.cli import main

def test_summary():
    stream=StringIO()
    show_generated(["app/models/Product.py","database/migrations/create_products.py"],stream=stream,color_mode=False)
    assert "CREATED  app/models/Product.py" in stream.getvalue()
    assert "Successfully created 2 file(s)." in stream.getvalue()
    assert "\x1b[" not in stream.getvalue()

def test_json():
    stream=StringIO()
    show_generated(["app/models/Product.py"],stream=stream,as_json=True)
    assert json.loads(stream.getvalue())=={"created":["app/models/Product.py"],"count":1}

def test_control_characters():
    stream=StringIO()
    show_generated(["a\x1b.py"],stream=stream,color_mode=False)
    assert "\x1b" not in stream.getvalue()

def test_controller_cli_json(tmp_path,monkeypatch,capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path/"main.py").write_text("")
    assert main(["make:controller","ProductController","--json"])==0
    data=json.loads(capsys.readouterr().out)
    assert data["count"]==1
    assert (tmp_path/data["created"][0]).is_file()
