from pyweb import release_installed_import_smoke as m
import pytest
from unittest.mock import patch
from types import SimpleNamespace

def test_import_names():
    assert m.import_names(['json','sys'])==('json','sys')

def test_import_roots():
    assert m.import_roots(['json.decoder','json.encoder'])==('json',)

def test_import_group_roots():
    assert m.import_group_roots(['json.decoder','sys'])=={'json':('json.decoder',),'sys':('sys',)}

def test_import_require_names():
    assert m.import_require_names(['json','sys'],['sys'])==('json','sys')

def test_import_manifest_digest():
    assert len(m.import_manifest_digest(['json']))==64

def test_import_manifest_changes():
    assert m.import_manifest_changes(['json'],['sys'])['added']==('sys',)

def test_import_smoke_each():
    assert _each()=={'json':True,'sys':False}

def test_import_smoke_report():
    assert _report()['failed']==('sys',)

def test_require_smoke_imports():
    assert _require()

def test_import_smoke_batches():
    assert _batches()==({'modules':('json',),'passed':True},{'modules':('sys',),'passed':False})

def _each():
    with patch.object(m,'smoke_import',side_effect=[True,False]): return m.import_smoke_each(['json','sys'],cwd='.')
def _report():
    with patch.object(m,'smoke_import',side_effect=[True,False]): return m.import_smoke_report(['json','sys'],cwd='.')
def _require():
    with patch.object(m,'smoke_import',return_value=False):
        with pytest.raises(RuntimeError): m.require_smoke_imports(['json'],cwd='.')
    return True
def _batches():
    with patch.object(m,'smoke_import',side_effect=[True,False]): return m.import_smoke_batches(['json','sys'],size=1,cwd='.')
