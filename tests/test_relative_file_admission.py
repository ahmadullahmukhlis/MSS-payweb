import pytest
from pyweb.relative_file_admission import admit_relative_files

def setup(tmp_path):
    (tmp_path / "a.txt").write_text("a")
    (tmp_path / "b.csv").write_text("b")
    return tmp_path

def test_valid_file(tmp_path):
    assert admit_relative_files(setup(tmp_path), ['a.txt'])[0][0] == 'a.txt'

def test_preserved_order(tmp_path):
    assert [k for k, _ in admit_relative_files(setup(tmp_path), ['b.csv', 'a.txt'])] == ['b.csv', 'a.txt']

def test_traversal_rejected(tmp_path):
    with pytest.raises(ValueError): admit_relative_files(setup(tmp_path), ['../a.txt'])

def test_missing_file(tmp_path):
    with pytest.raises(ValueError): admit_relative_files(setup(tmp_path), ['missing'])

def test_directory_rejected(tmp_path):
    (tmp_path / 'dir').mkdir()
    with pytest.raises(ValueError): admit_relative_files(tmp_path, ['dir'])

def test_normalized_duplicate(tmp_path):
    with pytest.raises(ValueError): admit_relative_files(setup(tmp_path), ['a.txt', './a.txt'])

def test_extension_allowlist(tmp_path):
    with pytest.raises(ValueError): admit_relative_files(setup(tmp_path), ['b.csv'], extensions=['.txt'])

def test_bounded_inventory(tmp_path):
    with pytest.raises(ValueError): admit_relative_files(setup(tmp_path), ['a.txt', 'b.csv'], maximum=1)

def test_symlink_escape(tmp_path):
    root = tmp_path / 'root'
    root.mkdir()
    (tmp_path / 'outside.txt').write_text('x')
    (root / 'link.txt').symlink_to(tmp_path / 'outside.txt')
    with pytest.raises(ValueError): admit_relative_files(root, ['link.txt'])

def test_control_rejected(tmp_path):
    with pytest.raises(ValueError): admit_relative_files(setup(tmp_path), ['a\ntxt'])
