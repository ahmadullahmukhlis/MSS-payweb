from pyweb.release_distribution_checksum_index import *
DIGEST = "a" * 64
MANIFEST = {"a.whl": DIGEST, "a.tar.gz": DIGEST}
def test_checksum_manifest_select(tmp_path):
    assert checksum_manifest_select(MANIFEST, ["a.whl"]) == {"a.whl": DIGEST}

def test_checksum_manifest_merge(tmp_path):
    assert checksum_manifest_merge(MANIFEST, MANIFEST) == MANIFEST

def test_checksum_manifest_names(tmp_path):
    assert checksum_manifest_names(MANIFEST) == ("a.tar.gz", "a.whl")

def test_checksum_manifest_require_names(tmp_path):
    assert checksum_manifest_require_names(MANIFEST, MANIFEST) == MANIFEST

def test_checksum_manifest_verify_digest(tmp_path):
    assert checksum_manifest_verify_digest(MANIFEST, checksum_manifest_digest(MANIFEST))

def test_checksum_manifest_count(tmp_path):
    assert checksum_manifest_count(MANIFEST) == 2

def test_checksum_manifest_read(tmp_path):
    assert (tmp_path.joinpath("sums").write_text(checksum_manifest_document(MANIFEST)), checksum_manifest_read(tmp_path / "sums"))[1] == MANIFEST

def test_checksum_manifest_write(tmp_path):
    assert checksum_manifest_write(tmp_path / "sums", MANIFEST).exists()

def test_checksum_manifest_roundtrip(tmp_path):
    assert checksum_manifest_roundtrip(MANIFEST) == MANIFEST

def test_checksum_manifest_verify_file(tmp_path):
    assert (checksum_manifest_write(tmp_path / "sums", MANIFEST), checksum_manifest_verify_file(tmp_path / "sums", checksum_manifest_digest(MANIFEST)))[1]
