import pytest
from pyweb import Storage


def test_streaming_atomic_failure_and_cleanup(tmp_path):
    disk = Storage(tmp_path / 'disk')
    disk.put('a/file', b'original')
    with pytest.raises(ValueError):
        disk.put_stream('a/file', [b'12', b'34'], max_bytes=3)
    assert disk.get('a/file') == b'original'
    def broken():
        yield b'new'
        raise RuntimeError('interrupted')
    with pytest.raises(RuntimeError):
        disk.put_stream('a/file', broken())
    assert disk.get('a/file') == b'original'
    assert list((disk.root / 'a').iterdir()) == [disk.root / 'a/file']
    assert disk.put_stream('a/file', [b'12', b'34'], max_bytes=4) == 4
    assert disk.get('a/file') == b'1234'


def test_copy_move_metadata_list(tmp_path):
    disk = Storage(tmp_path / 'disk')
    disk.put('a/file', b'hello')
    assert disk.copy('a/file', 'b/copied') == 5
    assert disk.metadata('b/copied')['size'] == 5
    with disk.open_read('b/copied') as stream:
        assert stream.read() == b'hello'
    disk.move('b/copied', 'a/moved')
    assert not disk.exists('b/copied')
    assert disk.files('a') == ['a/file', 'a/moved']
    disk.delete('a/file')
    disk.delete('a/file')
    assert disk.files() == ['a/moved']


def test_invalid_paths_and_symlinks(tmp_path):
    disk = Storage(tmp_path / 'disk')
    outside = tmp_path / 'outside'
    outside.mkdir()
    (outside / 'secret').write_bytes(b'secret')
    (disk.root / 'link').symlink_to(outside, target_is_directory=True)
    for name in ('', '.', '../outside/secret', str(outside / 'secret'), 'link/secret', 'a/../file'):
        with pytest.raises(ValueError):
            disk.path(name)
    assert disk.files() == []
    assert (outside / 'secret').read_bytes() == b'secret'
