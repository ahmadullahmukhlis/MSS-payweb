import hashlib
import pytest
from pyweb.precognition_browser import asset_bytes, asset_digest, inspect_asset, install, plan_install, verify_asset


def test_packaged_asset_digest():
    assert asset_digest() == hashlib.sha256(asset_bytes()).hexdigest()


def test_install_and_verify(tmp_path):
    path = install(tmp_path)
    assert path.read_bytes() == asset_bytes()
    assert verify_asset(tmp_path)


def test_missing_asset_plan(tmp_path):
    assert plan_install(tmp_path)["action"] == "create"
    assert not inspect_asset(tmp_path)["exists"]
    assert list(tmp_path.iterdir()) == []


def test_existing_conflict(tmp_path):
    path = tmp_path / "precognition.mjs"
    path.write_bytes(b"custom")
    assert plan_install(tmp_path)["action"] == "conflict"
    with pytest.raises(FileExistsError):
        install(tmp_path)
    assert path.read_bytes() == b"custom"


def test_idempotent_install(tmp_path):
    path = install(tmp_path)
    before = path.stat().st_mtime_ns
    assert plan_install(tmp_path, skip_identical=True)["action"] == "skip"
    assert install(tmp_path, skip_identical=True) == path
    assert path.stat().st_mtime_ns == before


def test_explicit_replacement(tmp_path):
    path = tmp_path / "precognition.mjs"
    path.write_bytes(b"old")
    assert plan_install(tmp_path, overwrite=True)["action"] == "replace"
    assert install(tmp_path, overwrite=True) == path
    assert verify_asset(tmp_path)


def test_digest_guard_before_write(tmp_path):
    with pytest.raises(ValueError, match="digest"):
        install(tmp_path, expected_sha256="0"*64)
    assert not list(tmp_path.iterdir())
    assert install(tmp_path, expected_sha256=asset_digest().upper()).is_file()


def test_symlink_denied(tmp_path):
    other = tmp_path / "other"
    other.write_bytes(b"preserve")
    (tmp_path / "precognition.mjs").symlink_to(other)
    with pytest.raises(ValueError):
        install(tmp_path, overwrite=True)
    assert other.read_bytes() == b"preserve"


def test_invalid_policy(tmp_path):
    with pytest.raises(ValueError):
        install(tmp_path, overwrite=1)
    with pytest.raises(ValueError):
        plan_install(tmp_path, skip_identical="yes")


def test_atomic_cleanup_on_publication_failure(tmp_path, monkeypatch):
    import pyweb.precognition_browser as module
    def fail(*args):
        raise OSError("simulated failure")
    monkeypatch.setattr(module.os, "link", fail)
    with pytest.raises(OSError):
        install(tmp_path)
    assert not list(tmp_path.iterdir())
