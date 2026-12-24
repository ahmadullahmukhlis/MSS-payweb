import ast
import tomllib
from pathlib import Path
from pyweb.scaffold import new_project


def generate(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    new_project("demo","html",False)
    return tmp_path/"demo"


def test_generated_main_syntax(tmp_path,monkeypatch):
    root=generate(tmp_path,monkeypatch)
    ast.parse((root/"main.py").read_text())


def test_redis_bootstrap_is_opt_in(tmp_path,monkeypatch):
    root=generate(tmp_path,monkeypatch)
    source=ast.parse((root/"main.py").read_text())
    nodes=[n for n in source.body if isinstance(n,ast.If) and "PYWEB_REDIS_QUEUE_URL" in ast.unparse(n.test)]
    assert len(nodes)==1
    assert "RedisQueueRegistry" in ast.unparse(nodes[0])
    assert "RedisQueueRegistry" not in ast.unparse(ast.Module(body=[n for n in source.body if n is not nodes[0]],type_ignores=[]))


def test_sql_queue_retained(tmp_path,monkeypatch):
    source=(generate(tmp_path,monkeypatch)/"main.py").read_text()
    assert "queue=Queue(db," in source and "register(queue)" in source


def test_cli_module_mapping(tmp_path,monkeypatch):
    source=(generate(tmp_path,monkeypatch)/"main.py").read_text()
    assert "redis_queues=redis_registry.queues" in source


def test_application_mapping_and_shutdown(tmp_path,monkeypatch):
    source=(generate(tmp_path,monkeypatch)/"main.py").read_text()
    assert "redis_registry.attach(app)" in source
    assert 'app.add_event_handler("shutdown",redis_registry.close)' in source


def test_optional_dependency(tmp_path,monkeypatch):
    root=generate(tmp_path,monkeypatch)
    data=tomllib.loads((root/"pyproject.toml").read_text())
    assert any("mss-pyweb[redis]" in v for v in data["project"]["optional-dependencies"]["redis"])
    assert not any("[redis]" in v for v in data["project"]["dependencies"])


def test_default_url_blank(tmp_path,monkeypatch):
    env=(generate(tmp_path,monkeypatch)/".env.example").read_text()
    assert "PYWEB_REDIS_QUEUE_URL=\n" in env


def test_env_parameters(tmp_path,monkeypatch):
    env=(generate(tmp_path,monkeypatch)/".env.example").read_text()
    for key in ("NAMESPACE","NAMES","ATTEMPTS","LEASE","MAX_BYTES","TIMEOUT"):
        assert "PYWEB_REDIS_QUEUE_"+key+"=" in env


def test_redis_handlers_are_distinct_inventories(tmp_path,monkeypatch):
    root=generate(tmp_path,monkeypatch)
    scope={}
    exec((root/"app/jobs/__init__.py").read_text(),scope)
    inventory=scope["redis_handlers"](("mail","reports"))
    assert set(inventory)=={"mail","reports"}
    inventory["mail"].clear()
    assert callable(inventory["reports"]["example"])


def test_redis_and_sql_example_signatures(tmp_path,monkeypatch,capsys):
    root=generate(tmp_path,monkeypatch)
    scope={}
    exec((root/"app/jobs/__init__.py").read_text(),scope)
    scope["example"]("sql")
    scope["redis_example"]("redis",object())
    assert capsys.readouterr().out.splitlines()==["sql","redis"]
