import pytest
from fastapi import FastAPI
from pyweb.boost import ProjectContext
@pytest.fixture
def c(tmp_path):
    (tmp_path/'docs').mkdir()
    (tmp_path/'docs'/'intro.md').write_text('Hello')
    return ProjectContext(tmp_path,packages=('pytest',),documents=('docs/intro.md',))

def test_package_names(c):
    assert c.package_names()==('pytest',)

def test_document_names(c):
    assert c.document_names()==('docs/intro.md',)

def test_document_sizes(c):
    assert c.document_sizes()=={'docs/intro.md':5}

def test_document_digests(c):
    assert len(c.document_digests()['docs/intro.md'])==64

def test_require_packages(c):
    assert c.require_packages()['pytest']

def test_select_documents(c):
    assert c.select_documents([]).docs()=={}

def test_select_packages(c):
    assert c.select_packages([]).roster()=={}

def test_snapshot_bytes(c):
    import json
    assert json.loads(c.snapshot_bytes(FastAPI()))['routes']=={}

def test_snapshot_digest(c):
    assert len(c.snapshot_digest(FastAPI()))==64

def test_context_report(c):
    assert c.context_report()['documentation_bytes']==5
