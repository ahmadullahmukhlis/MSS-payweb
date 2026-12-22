from pyweb import storage_directory_manifest_pagination as m
import pytest
class Disk:
    def files(self,directory=None):return ['a.txt','b.txt']
    def metadata(self,name):return {'size':1 if name=='a.txt' else 2}

def test_directory_snapshot():
    assert m.directory_snapshot(Disk())=={'a.txt':1,'b.txt':2}

def test_directory_snapshot_validate():
    assert m.directory_snapshot_validate({'b':2,'a':1})=={'a':1,'b':2}

def test_directory_snapshot_digest():
    assert len(m.directory_snapshot_digest(m.directory_snapshot(Disk())))==64

def test_directory_snapshot_page():
    assert m.directory_snapshot_page(m.directory_snapshot(Disk()),limit=1)['next_cursor']=='a.txt'

def test_directory_snapshot_page_verified():
    assert m.directory_snapshot_page_verified(m.directory_snapshot(Disk()),m.directory_snapshot_digest(m.directory_snapshot(Disk())))['entries'][1]['size']==2

def test_directory_snapshot_report():
    assert m.directory_snapshot_report(m.directory_snapshot(Disk()))['bytes']==3

def test_directory_snapshot_changes():
    assert m.directory_snapshot_changes({'a':1},{'a':2})['resized']==('a',)

def test_directory_snapshot_require_current():
    assert m.directory_snapshot_require_current(Disk(),m.directory_snapshot(Disk()))=={'a.txt':1,'b.txt':2}

def test_directory_snapshot_authorized():
    assert m.directory_snapshot_authorized(Disk(),actor=1,authorize=lambda a,k:k=='a.txt')=={'a.txt':1}

def test_directory_snapshot_select():
    assert m.directory_snapshot_select(m.directory_snapshot(Disk()),minimum=2)=={'b.txt':2}
