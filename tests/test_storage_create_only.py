from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from pyweb.filesystem import Storage


def test_create_only_write_and_copy(tmp_path):
    disk = Storage(tmp_path)
    disk.put('object', b'original', overwrite=False)
    with pytest.raises(FileExistsError):
        disk.put('object', b'replacement', overwrite=False)
    assert disk.get('object') == b'original'
    assert disk.copy('object', 'copy', overwrite=False) == 8
    with pytest.raises(FileExistsError):
        disk.copy('object', 'copy', overwrite=False)
    disk.put('object', b'new')
    assert disk.get('object') == b'new'
    assert sorted(p.name for p in tmp_path.iterdir()) == ['copy', 'object']


def test_concurrent_create_only_publishes_one_complete_object(tmp_path):
    disk = Storage(tmp_path)
    ready = Barrier(2)
    def publish(payload):
        def chunks():
            yield payload[:1]
            ready.wait(timeout=5)
            yield payload[1:]
        try:
            disk.put_stream('key', chunks(), overwrite=False)
            return payload
        except FileExistsError:
            return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(publish, [b'first', b'second']))
    winners = [value for value in results if value is not None]
    assert len(winners) == 1
    assert disk.get('key') == winners[0]
    assert [p.name for p in tmp_path.iterdir()] == ['key']


def test_create_only_validation_and_budget_cleanup(tmp_path):
    disk = Storage(tmp_path)
    with pytest.raises(ValueError):
        disk.put_stream('key', [b'ab'], max_bytes=1, overwrite=False)
    with pytest.raises(ValueError):
        disk.put('key', b'a', overwrite=1)
    assert list(tmp_path.iterdir()) == []
