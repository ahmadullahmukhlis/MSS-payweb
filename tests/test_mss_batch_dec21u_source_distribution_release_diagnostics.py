from pyweb import release_sdist_content_contract as m
import tarfile,io
import pytest
@pytest.fixture
def archive(tmp_path):
    path=tmp_path/'dist.tar.gz'
    with tarfile.open(path,'w:gz') as tar:
        for name,raw in [('pyproject.toml',b'a'),('PKG-INFO',b'bb'),('src/x.py',b'ccc')]:
            entry=tarfile.TarInfo('pkg-1/'+name);entry.size=len(raw);tar.addfile(entry,io.BytesIO(raw))
    return path

def test_sdist_inventory(archive):
    assert m.sdist_inventory(archive)=={'pyproject.toml':1,'PKG-INFO':2,'src/x.py':3}

def test_sdist_file_names(archive):
    assert m.sdist_file_names(archive)==('PKG-INFO','pyproject.toml','src/x.py')

def test_sdist_file_count(archive):
    assert m.sdist_file_count(archive)==3

def test_sdist_total_bytes(archive):
    assert m.sdist_total_bytes(archive)==6

def test_sdist_largest_files(archive):
    assert m.sdist_largest_files(archive,limit=1)==(('src/x.py',3),)

def test_sdist_extension_counts(archive):
    assert m.sdist_extension_counts(archive)['.py']==1

def test_sdist_inventory_changes(archive):
    assert m.sdist_inventory_changes({'a':1},{'a':2})['size_changed']==('a',)

def test_sdist_required_report(archive):
    assert m.sdist_required_report(archive,['missing'])['missing']==('missing',)

def test_sdist_file_size_budget(archive):
    assert m.sdist_file_size_budget(archive,maximum=3)['src/x.py']==3

def test_sdist_release_report(archive):
    assert m.sdist_release_report(archive)['files']==3
