from types import SimpleNamespace
import pytest
from pyweb import package_provider_discovery as m
class Base:pass
class Provider(Base):pass
def entry(package="my-pkg"):
    return SimpleNamespace(name="sample",value="example:Provider",dist=SimpleNamespace(metadata={"Name":package}),load=lambda:Provider)
def test_load():
    e=entry()
    assert isinstance(m.resolve_providers([e],{"sample":"my_pkg"},expected_type=Base)[0],Provider)
    assert m.provider_manifest([e],{"sample":"my-pkg"})[0]["package"]=="my-pkg"
def test_unapproved():
    with pytest.raises(PermissionError):m.approved_entries([entry("wrong")],{"sample":"my-pkg"})
    with pytest.raises(ValueError):m.approved_entries([entry(),entry()],{"sample":"my-pkg"})
