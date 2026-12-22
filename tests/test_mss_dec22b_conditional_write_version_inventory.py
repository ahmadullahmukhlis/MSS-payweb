from pyweb import http_conditional_write_policy as m
from fastapi import HTTPException
import pytest
versions={'a':'"v1"','b':None}
ops=[{'resource':'a','operation':'update','header':'"v1"'},{'resource':'b','operation':'create','header':'*'}]

def test_conditional_version_inventory():
    assert m.conditional_version_inventory(versions)==versions

def test_conditional_write_batch():
    assert all(v['allowed'] for v in m.conditional_write_batch(ops,versions))

def test_conditional_write_require_batch():
    assert len(m.conditional_write_require_batch(ops,versions))==2

def test_conditional_write_batch_report():
    assert m.conditional_write_batch_report(ops,versions)['ready']

def test_conditional_version_changes():
    assert m.conditional_version_changes(versions,{'a':'"v2"','b':None})['changed']==('a',)

def test_conditional_version_digest():
    assert len(m.conditional_version_digest(versions))==64

def test_conditional_version_verify():
    assert m.conditional_version_verify(versions,m.conditional_version_digest(versions))==versions

def test_conditional_version_checkpoint():
    assert m.conditional_version_checkpoint(versions)['versions']==versions

def test_conditional_version_restore():
    assert m.conditional_version_restore(m.conditional_version_checkpoint(versions))==versions

def test_conditional_write_checkpoint_gate():
    assert len(m.conditional_write_checkpoint_gate(ops,versions,m.conditional_version_checkpoint(versions)))==2

