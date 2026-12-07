import io
from unittest.mock import Mock
import pytest
from pyweb.services import S3Storage


def disk():
    client = Mock()
    return S3Storage('private', prefix='tenant-a', client=client), client


def test_upload_limits_and_prefix():
    s, c = disk()
    def upload(stream, bucket, key):
        assert (bucket, key, stream.read()) == ('private', 'tenant-a/a.txt', b'abc')
    c.upload_fileobj.side_effect = upload
    assert s.put_stream('a.txt', [b'a', b'bc'], max_bytes=3) == 3
    with pytest.raises(ValueError):
        s.put_stream('a.txt', [b'1234'], max_bytes=3)
    assert c.upload_fileobj.call_count == 1
    for name in ('../x', '/x', 'a//b', 'a/./b', 'a\\b', '', 'x\n'):
        with pytest.raises(ValueError):
            s.put(name, b'x')
    assert not c.put_object.called


def test_read_copy_and_url():
    s, c = disk()
    body = io.BytesIO(b'abc')
    c.get_object.return_value = {'Body': body}
    assert s.get('a.txt') == b'abc' and body.closed
    s.copy('a.txt', 'b.txt')
    c.copy_object.assert_called_once_with(Bucket='private', Key='tenant-a/b.txt',
        CopySource={'Bucket':'private', 'Key':'tenant-a/a.txt'})
    c.generate_presigned_url.return_value = 'https://example.test/signed'
    assert s.temporary_url('b.txt') == 'https://example.test/signed'
    c.generate_presigned_url.assert_called_once_with('get_object',
        Params={'Bucket':'private', 'Key':'tenant-a/b.txt'}, ExpiresIn=300, HttpMethod='GET')
    with pytest.raises(ValueError):
        s.temporary_url('b.txt', expires=3601)


def test_metadata_and_missing_permissions():
    botocore = pytest.importorskip('botocore.exceptions')
    s, c = disk()
    c.head_object.return_value = {'ContentLength': 3}
    assert s.metadata('file')['size'] == 3
    assert s.exists('file')
    c.head_object.side_effect = botocore.ClientError({'Error':{'Code':'404'}}, 'HeadObject')
    assert not s.exists('file')
    c.head_object.side_effect = botocore.ClientError({'Error':{'Code':'403'}}, 'HeadObject')
    with pytest.raises(botocore.ClientError):
        s.exists('file')


def test_paginated_list_is_scoped():
    s, c = disk()
    c.list_objects_v2.return_value = {'Contents': [
        {'Key':'tenant-a/docs/a'}, {'Key':'tenant-a/docs/'},
        {'Key':'tenant-a/docs/../secret'}, {'Key':'tenant-b/docs/b'}],
        'IsTruncated':True, 'NextContinuationToken':'next'}
    assert s.list_page('docs', limit=5, cursor='first') == {'files':['docs/a'], 'next_cursor':'next'}
    c.list_objects_v2.assert_called_once_with(Bucket='private', Prefix='tenant-a/docs/',
        MaxKeys=5, ContinuationToken='first')
