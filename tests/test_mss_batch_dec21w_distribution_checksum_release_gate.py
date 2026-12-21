from pyweb import release_distribution_checksum_index as m
import pytest
@pytest.fixture
def root(tmp_path):
    (tmp_path/'demo.whl').write_bytes(b'a')
    (tmp_path/'demo.tar.gz').write_bytes(b'bb')
    return tmp_path

def test_validate_checksum_manifest(root):
    assert len(m.validate_checksum_manifest(m.distribution_checksums(root)))==2

def test_checksum_manifest_document(root):
    assert len(m.checksum_manifest_document(m.distribution_checksums(root)).splitlines())==2

def test_checksum_manifest_parse(root):
    assert m.checksum_manifest_parse(m.checksum_manifest_document(m.distribution_checksums(root)))==m.distribution_checksums(root)

def test_checksum_manifest_changes(root):
    assert m.checksum_manifest_changes(m.distribution_checksums(root),m.distribution_checksums(root))['changed']==()

def test_checksum_verify(root):
    assert m.checksum_verify(root,m.distribution_checksums(root))==m.distribution_checksums(root)

def test_checksum_manifest_digest(root):
    assert len(m.checksum_manifest_digest(m.distribution_checksums(root)))==64

def test_checksum_manifest_kinds(root):
    assert m.checksum_manifest_kinds(m.distribution_checksums(root))['wheel']==('demo.whl',)

def test_checksum_require_kinds(root):
    assert len(m.checksum_require_kinds(m.distribution_checksums(root)))==2

def test_checksum_release_report(root):
    assert m.checksum_release_report(root)['count']==2

def test_checksum_require_release(root):
    assert len(m.checksum_require_release(root,m.distribution_checksums(root)))==2
