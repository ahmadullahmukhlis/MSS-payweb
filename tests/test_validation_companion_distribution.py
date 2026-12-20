import pytest
from pathlib import Path
import importlib
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/validation/src"))
    return importlib.import_module("mss_pyweb_validation")
@pytest.fixture
def validator(pkg):return pkg.Validator({"name":"required|string"},reject_unknown=True)
def test_valid(pkg,validator):assert pkg.validate_batch(validator,[{"name":"A"},{"name":"B"}])==[{"name":"A"},{"name":"B"}]
def test_empty(pkg,validator):assert pkg.validate_batch(validator,[])==[]
def test_generator(pkg,validator):assert pkg.validate_batch(validator,iter([{"name":"A"}]))==[{"name":"A"}]
def test_errors(pkg,validator):
    with pytest.raises(pkg.BatchValidationError) as e:pkg.validate_batch(validator,[{},{"name":"A"},{"name":1}])
    assert set(e.value.errors)=={0,2}
def test_unknown(pkg,validator):
    with pytest.raises(pkg.BatchValidationError):pkg.validate_batch(validator,[{"name":"A","extra":True}])
def test_limit(pkg,validator):
    with pytest.raises(ValueError):pkg.validate_batch(validator,[{},{}],maximum=1)
def test_exact(pkg,validator):assert len(pkg.validate_batch(validator,[{"name":"A"}],maximum=1))==1
def test_scalar(pkg,validator):
    with pytest.raises(ValueError):pkg.validate_batch(validator,"bad")
def test_bool(pkg,validator):
    with pytest.raises(ValueError):pkg.validate_batch(validator,[],maximum=True)
def test_type(pkg):
    with pytest.raises(TypeError):pkg.validate_batch(None,[])
