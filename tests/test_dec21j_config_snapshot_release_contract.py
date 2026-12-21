from tempfile import TemporaryDirectory
from pathlib import Path
from threading import Lock
from pyweb.config_safe_snapshot import snapshot_bytes,snapshot_digest,write_snapshot

def _verify(fn,row):
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'config.json';write_snapshot(row,path);return fn(path,snapshot_digest(row))
def _load(fn,row):
    return _verify(lambda p,d:fn(p,d,database_url='sqlite://'),row)
def _replace(fn,row):
    return _verify(lambda p,d:fn(p,d,{**row,'debug':True},lock=Lock()),row)
def _check(fn,row):
    return _verify(lambda p,d:fn(p,row),row)

from pyweb.config_safe_snapshot import snapshot_decode, snapshot_verified, snapshot_to_settings, snapshot_load_verified, snapshot_compare_write, snapshot_public_diff, snapshot_release_gate, snapshot_inventory, snapshot_fleet_gate, snapshot_check_file

def test_snapshot_decode():
    row={'name':'PyWeb','environment':'local','debug':False,'cors_origins':[]}
    assert snapshot_decode(snapshot_bytes(row))==row


def test_snapshot_verified():
    row={'name':'PyWeb','environment':'local','debug':False,'cors_origins':[]}
    assert _verify(snapshot_verified,row)==row


def test_snapshot_to_settings():
    row={'name':'PyWeb','environment':'local','debug':False,'cors_origins':[]}
    assert snapshot_to_settings(row,database_url='sqlite://').database_url=='sqlite://'


def test_snapshot_load_verified():
    row={'name':'PyWeb','environment':'local','debug':False,'cors_origins':[]}
    assert _load(snapshot_load_verified,row).name=='PyWeb'


def test_snapshot_compare_write():
    row={'name':'PyWeb','environment':'local','debug':False,'cors_origins':[]}
    assert _replace(snapshot_compare_write,row)==snapshot_digest({**row,'debug':True})


def test_snapshot_public_diff():
    row={'name':'PyWeb','environment':'local','debug':False,'cors_origins':[]}
    assert snapshot_public_diff(row,{**row,'debug':True})['critical']==('debug',)


def test_snapshot_release_gate():
    row={'name':'PyWeb','environment':'local','debug':False,'cors_origins':[]}
    assert snapshot_release_gate(row,row)['changed']==()


def test_snapshot_inventory():
    row={'name':'PyWeb','environment':'local','debug':False,'cors_origins':[]}
    assert snapshot_inventory({'node':row})['node']['sha256']==snapshot_digest(row)


def test_snapshot_fleet_gate():
    row={'name':'PyWeb','environment':'local','debug':False,'cors_origins':[]}
    assert snapshot_fleet_gate(row,{'node':row})['ready']


def test_snapshot_check_file():
    row={'name':'PyWeb','environment':'local','debug':False,'cors_origins':[]}
    assert _check(snapshot_check_file,row)['changed']==()
