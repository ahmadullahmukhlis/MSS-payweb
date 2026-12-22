from pyweb import storage_content_addressed as m
import pytest
def store():
    data={};return m.ContentStore(data.__setitem__,data.__getitem__)

def test_plan_content():
    assert len(store().plan_content([b'a',b'a']))==1

def test_content_manifest():
    assert list(store().content_manifest([b'a']).values())==[1]

def test_put_deduplicated():
    assert len(store().put_deduplicated([b'a',b'a']))==1

def test_manifest_validate():
    assert store().manifest_validate(store().content_manifest([b'a']))==store().content_manifest([b'a'])

def test_manifest_missing():
    assert len(store().manifest_missing(store().content_manifest([b'a'])))==1

def test_manifest_read():
    assert _read()==[b'a']

def test_manifest_copy():
    assert _copy()==1

def test_manifest_report():
    assert store().manifest_report(store().content_manifest([b'a']))['missing_bytes']==1

def test_manifest_require_complete():
    assert _complete()['objects']==1

def test_manifest_authorized_copy():
    assert _copy(True)==1

def _read():
    s=store();s.put(b'a');return list(s.manifest_read(s.content_manifest([b'a'])).values())
def _copy(auth=False):
    s=store();s.put(b'a');target=store();manifest=s.content_manifest([b'a'])
    if auth:return len(s.manifest_authorized_copy(manifest,target,actor=1,authorize=lambda *v:True))
    return len(s.manifest_copy(manifest,target))
def _complete():
    s=store();s.put(b'a');return s.manifest_require_complete(s.content_manifest([b'a']))
