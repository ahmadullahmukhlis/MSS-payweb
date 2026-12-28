import uuid

import pytest

from pyweb import filesystem_upload_name_policy as u


def test_rename_reuses_one_shot_extension_policy():
    assert u.upload_rename("a.pdf", "b", extensions=iter([".PDF"])) == "b.pdf"


def test_generated_name_reuses_one_shot_extension_policy():
    assert u.upload_generated_name("a.PDF", extensions=iter([".pdf"])).endswith(".pdf")


def test_empty_inventory_still_validates_policy():
    with pytest.raises(ValueError):
        u.upload_inventory([], extensions=["pdf"])
    with pytest.raises(ValueError):
        u.upload_inventory([], extensions=[])


def test_mapping_is_not_an_upload_sequence():
    with pytest.raises(ValueError):
        u.upload_inventory({"a.pdf": 1})
    with pytest.raises(TypeError):
        u.upload_name("a.pdf", extensions={".pdf": True})


def test_generated_plan_rejects_collision(monkeypatch):
    monkeypatch.setattr(uuid, "uuid4", lambda: uuid.UUID(int=1))
    with pytest.raises(ValueError, match="collision"):
        u.upload_generated_plan("uploads", ["a.pdf", "b.pdf"])


def test_dangling_destination_symlink_is_occupied(tmp_path):
    directory = tmp_path / "uploads"
    directory.mkdir()
    (directory / "a.pdf").symlink_to(directory / "missing.pdf")
    with pytest.raises(FileExistsError):
        u.upload_require_available(tmp_path, "uploads", ["a.pdf"])
