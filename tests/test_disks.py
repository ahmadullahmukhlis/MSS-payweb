from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock
import pytest
from pyweb.disks import Disks
from pyweb.s3_storage import S3Storage


def test_named_local_disks(tmp_path):
    disks = Disks(default='private')
    disks.local('private', tmp_path / 'private')
    disks.local('archive', tmp_path / 'archive')
    assert disks.names() == ('archive', 'private')
    disks.disk().put('report.txt', b'private')
    disks.disk('archive').put('report.txt', b'archive')
    assert disks.disk().get('report.txt') == b'private'
    assert disks.disk('archive').get('report.txt') == b'archive'
    with pytest.raises(KeyError):
        disks.disk('missing')
    with pytest.raises(ValueError):
        disks.local('private', tmp_path)
    with pytest.raises(ValueError):
        disks.local('../bad', tmp_path)


def test_lazy_factory_single_instance(tmp_path):
    disks = Disks()
    factory = Mock(return_value=Mock())
    disks.register('local', factory)
    assert not factory.called
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: disks.disk(), range(32)))
    assert all(x is results[0] for x in results)
    factory.assert_called_once_with()


def test_s3_injection():
    disks = Disks(default='remote')
    client = Mock()
    disks.s3('remote', 'bucket', prefix='private', client=client)
    assert isinstance(disks.disk(), S3Storage)
    disks.disk().put('a.txt', b'abc')
    client.put_object.assert_called_once_with(Bucket='bucket', Key='private/a.txt', Body=b'abc')


def test_failed_factory_can_retry():
    disks = Disks()
    factory = Mock(side_effect=[RuntimeError('unavailable'), object(), Mock()])
    disks.register('local', factory)
    with pytest.raises(RuntimeError):
        disks.disk()
    with pytest.raises(TypeError):
        disks.disk()
    result = disks.disk()
    assert result is disks.disk()
    assert factory.call_count == 3
