from pyweb import reactive_component_state_revision as m
from fastapi import HTTPException
from types import SimpleNamespace
import pytest
rows={'a':1,'b':2}

def test_revision_inventory():
    assert m.revision_inventory(rows)==rows

def test_revision_batch_plan():
    assert m.revision_batch_plan(rows,rows)=={'a':2,'b':3}

def test_revision_conflicts():
    assert m.revision_conflicts(rows,{'a':2,'b':2})['changed']==('a',)

def test_revision_batch_report():
    assert m.revision_batch_report(rows,rows)['ready']

def test_revision_action_data():
    assert m.revision_action_data(SimpleNamespace(revision=1))==1

def test_revision_authorized_action():
    assert m.revision_authorized_action(lambda *v:1,lambda *v:True,lambda *v:True)(1,SimpleNamespace(revision=1))==2

def test_revision_batch_action():
    assert m.revision_batch_action(lambda *v:rows,lambda *v:True,lambda *v:True)(1,rows)=={'a':2,'b':3}

def test_revision_digest():
    assert len(m.revision_digest(rows))==64

def test_revision_checkpoint():
    assert m.revision_checkpoint(rows)['revisions']==rows

def test_revision_checkpoint_restore():
    assert m.revision_checkpoint_restore(m.revision_checkpoint(rows))==rows

