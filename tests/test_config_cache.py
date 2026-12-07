import json
import os
import pytest
from pyweb.config_cache import Config
from pyweb.cli import main
from pyweb.scaffold import new_project


def test_snapshot_and_clear(tmp_path, monkeypatch):
    config = tmp_path / 'config'
    config.mkdir()
    source = config / 'app.json'
    source.write_text('{"pagination":{"size":20}}')
    monkeypatch.setenv('APP_KEY', 'environment-only-secret')
    assert Config.load(tmp_path).get('app.pagination.size') == 20
    path = Config.build(tmp_path)
    assert path.stat().st_mode & 0o777 == 0o600
    assert 'environment-only-secret' not in path.read_text()
    source.write_text('{"pagination":{"size":40}}')
    assert Config.load(tmp_path).get('app.pagination.size') == 20
    assert Config.load(tmp_path, cached=False).get('app.pagination.size') == 40
    Config.clear(tmp_path)
    Config.clear(tmp_path)
    assert Config.load(tmp_path).get('app.pagination.size') == 40


def test_copy_and_invalid_json(tmp_path):
    cfg = Config({'app': {'items': [1]}})
    result = cfg.get('app.items')
    result.append(2)
    assert cfg.get('app.items') == [1]
    assert cfg.get('app.missing', 5) == 5
    cache = Config.cache_path(tmp_path)
    cache.parent.mkdir(parents=True)
    cache.write_text('{"invalid":NaN}')
    with pytest.raises(ValueError):
        Config.load(tmp_path)
    Config.clear(tmp_path)


def test_cli_and_generated_config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    root = new_project('demo')
    monkeypatch.chdir(root)
    assert Config.load().get('application.pagination.per_page') == 20
    assert main(['config:cache']) == 0
    assert Config.cache_path().is_file()
    assert main(['config:clear']) == 0
    assert not Config.cache_path().exists()
    from pathlib import Path
    assert 'bootstrap/cache/' in Path('.gitignore').read_text()
