import json
from io import StringIO
from pyweb.cli_about import application_information, show_about

def test_about_outside_project(tmp_path):
    result=application_information(tmp_path,"1.2.3")
    assert result["Environment"]["Version"]=="1.2.3"
    assert result["Application"]["Project detected"]=="No"

def test_about_never_imports_project_or_reads_secrets(tmp_path):
    (tmp_path/"main.py").write_text("raise RuntimeError('must not import')")
    (tmp_path/".env").write_text("APP_KEY=secret-value")
    stream=StringIO()
    show_about(tmp_path,"1.2.3",as_json=True,stream=stream)
    assert "secret-value" not in stream.getvalue()
    assert json.loads(stream.getvalue())["Application"]["Project detected"]=="Yes"

def test_about_section(tmp_path):
    stream=StringIO()
    show_about(tmp_path,"1.2.3",section="dependencies",as_json=True,stream=stream)
    assert list(json.loads(stream.getvalue()))==["Dependencies"]

def test_about_plain_text(tmp_path):
    stream=StringIO()
    show_about(tmp_path,"1.2.3",color_mode=False,stream=stream)
    assert "Application information" in stream.getvalue()
    assert "\x1b[" not in stream.getvalue()
