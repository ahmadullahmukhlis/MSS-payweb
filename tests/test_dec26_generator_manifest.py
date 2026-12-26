from copy import deepcopy

import pytest

from pyweb.cli_generator_manifest import (
    generation_manifest, manifest_bytes, read_generation_manifest, manifest_sources,
    manifest_report, apply_generation_manifest, save_generation_manifest, load_generation_manifest,
)


@pytest.fixture
def root(tmp_path):
    (tmp_path / "main.py").write_text("")
    return tmp_path


def test_roundtrip(root):
    value = generation_manifest({"app/x.py": "x=1"}, root=root)
    assert read_generation_manifest(manifest_bytes(value)) == value


def test_exact_apply(root):
    value = generation_manifest({"database/migrations/123_create_x.py": "x=1"}, root=root)
    apply_generation_manifest(value, root=root, expected_digest=value["digest"])
    assert (root / "database/migrations/123_create_x.py").read_text() == "x=1"


def test_review_without_writes(root):
    value = generation_manifest({"app/x.py": "x=1"}, root=root)
    assert manifest_report(value, root=root)["ready"]
    assert not (root / "app").exists()


def test_changed_source(root):
    value = generation_manifest({"x.py": "x=1"}, root=root)
    value["files"][0]["source"] = "x=2"
    with pytest.raises(ValueError):
        manifest_sources(value)


def test_approval_required(root):
    value = generation_manifest({"x.py": "x=1"}, root=root)
    for expected in (None, "0"*64):
        with pytest.raises(ValueError):
            apply_generation_manifest(value, root=root, expected_digest=expected)


def test_conflict_after_review(root):
    value = generation_manifest({"x.py": "x=1"}, root=root)
    (root / "x.py").write_text("existing")
    with pytest.raises(FileExistsError):
        apply_generation_manifest(value, root=root, expected_digest=value["digest"])
    assert (root / "x.py").read_text() == "existing"


def test_duplicate_json():
    with pytest.raises(ValueError):
        read_generation_manifest(b'{"version":1,"version":1}')


def test_path_escape(root):
    value = generation_manifest({"x.py": "x=1"}, root=root)
    value["files"][0]["path"] = "../x.py"
    with pytest.raises(ValueError):
        manifest_sources(value)


def test_duplicate_file(root):
    value = generation_manifest({"x.py": "x=1"}, root=root)
    value["files"].append(deepcopy(value["files"][0]))
    with pytest.raises(ValueError):
        manifest_sources(value)


def test_save_load_no_overwrite(root):
    value = generation_manifest({"x.py": "x=1"}, root=root)
    path = root / "review.json"
    save_generation_manifest(value, path)
    assert load_generation_manifest(path) == value
    with pytest.raises(FileExistsError):
        save_generation_manifest(value, path)
