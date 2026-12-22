from pyweb import storage_verified_read_snapshot as m
import io
import pytest
class Storage:
    def open_read(self,name):return io.BytesIO({'a':b'a','b':b'bb'}[name])
a={'size':1,'sha256':m.hashlib.sha256(b'a').hexdigest()}
b={'size':2,'sha256':m.hashlib.sha256(b'bb').hexdigest()}
entries={'a':a,'b':b}

def test_snapshot_select_entries():
    assert m.snapshot_select_entries(entries,['b'])=={'b':b}

def test_snapshot_selection_bytes():
    assert m.snapshot_selection_bytes(entries,['a','b'])==3

def test_snapshot_require_selection_budget():
    assert m.snapshot_require_selection_budget(entries,['a'],1)=={'a':a}

def test_snapshot_read_selection():
    assert m.snapshot_read_selection(Storage(),entries,['a'],actor='u',authorize=lambda *a:True)=={'a':b'a'}

def test_snapshot_selection_digest():
    assert m.snapshot_selection_digest(entries,['a'])==m.snapshot_manifest_digest({'a':a})

def test_snapshot_require_manifest_digest():
    assert m.snapshot_require_manifest_digest(entries,m.snapshot_manifest_digest(entries))==entries

def test_snapshot_confirmed_batch():
    assert m.snapshot_confirmed_batch(Storage(),entries,m.snapshot_manifest_digest(entries),actor='u',authorize=lambda *a:True)['b']==b'bb'

def test_snapshot_manifest_changes():
    assert m.snapshot_manifest_changes({'a':a},entries)['added']==('b',)

def test_snapshot_read_changed():
    assert m.snapshot_read_changed(Storage(),{'a':a},entries,actor='u',authorize=lambda *a:True)=={'b':b'bb'}

def test_snapshot_selection_report():
    assert m.snapshot_selection_report(entries,['b'])['bytes']==2
