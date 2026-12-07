import importlib.util
import pytest
from pyweb.cli import main
from pyweb.resources import Resource
from pyweb.validation import Validator, ValidationError


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_new_generators(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'main.py').touch()
    assert main(['make:resource', 'ProductResource']) == 0
    assert main(['make:observer', 'ProductObserver']) == 0
    assert main(['make:validator', 'ProductValidator']) == 0
    resource = load(tmp_path / 'app/resources/ProductResource.py').ProductResource
    assert issubclass(resource, Resource)
    assert resource.one({'id': 1, 'internal': 'hidden'}) == {'data': {'id': 1}}
    observer = load(tmp_path / 'app/observers/ProductObserver.py').ProductObserver
    assert callable(observer().after_insert)
    validator = load(tmp_path / 'app/requests/ProductValidator.py').ProductValidator()
    assert isinstance(validator, Validator)
    assert validator.validate({}) == {}
    with pytest.raises(ValidationError):
        validator.validate({'unexpected': True})


def test_no_overwrite_or_invalid_identifier(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'main.py').touch()
    assert main(['make:resource', 'Example']) == 0
    path = tmp_path / 'app/resources/Example.py'
    original = path.read_text()
    with pytest.raises(SystemExit):
        main(['make:resource', 'Example'])
    with pytest.raises(SystemExit):
        main(['make:observer', '../bad'])
    assert path.read_text() == original
