from pyweb.s3_storage import S3Storage

def test_put_lines():
    import io
    from unittest.mock import Mock
    client=Mock()
    client.get_object.side_effect=lambda **kwargs:{'Body':io.BytesIO(b'a\nb\n')}
    disk=S3Storage('bucket',client=client)
    assert disk.put_lines('x',['a','b'])==4

def test_get_lines():
    import io
    from unittest.mock import Mock
    client=Mock()
    client.get_object.side_effect=lambda **kwargs:{'Body':io.BytesIO(b'a\nb\n')}
    disk=S3Storage('bucket',client=client)
    assert disk.get_lines('x')==['a','b']

def test_iter_lines():
    import io
    from unittest.mock import Mock
    client=Mock()
    client.get_object.side_effect=lambda **kwargs:{'Body':io.BytesIO(b'a\nb\n')}
    disk=S3Storage('bucket',client=client)
    assert list(disk.iter_lines('x'))==['a','b']

def test_put_json_lines():
    import io
    from unittest.mock import Mock
    client=Mock()
    client.get_object.side_effect=lambda **kwargs:{'Body':io.BytesIO(b'a\nb\n')}
    disk=S3Storage('bucket',client=client)
    assert disk.put_json_lines('x',[{'a':1}])==8

def test_get_json_lines():
    import io
    from unittest.mock import Mock
    client=Mock()
    client.get_object.side_effect=lambda **kwargs:{'Body':io.BytesIO(b'a\nb\n')}
    disk=S3Storage('bucket',client=client)
    client.get_object.side_effect=lambda **kwargs:{'Body':io.BytesIO(b'{"id":1}\n')}
    assert disk.get_json_lines('x')==[{'id':1}]

def test_iter_json_lines():
    import io
    from unittest.mock import Mock
    client=Mock()
    client.get_object.side_effect=lambda **kwargs:{'Body':io.BytesIO(b'a\nb\n')}
    disk=S3Storage('bucket',client=client)
    client.get_object.side_effect=lambda **kwargs:{'Body':io.BytesIO(b'{"id":1}\n')}
    assert list(disk.iter_json_lines('x'))==[{'id':1}]

def test_count_lines():
    import io
    from unittest.mock import Mock
    client=Mock()
    client.get_object.side_effect=lambda **kwargs:{'Body':io.BytesIO(b'a\nb\n')}
    disk=S3Storage('bucket',client=client)
    assert disk.count_lines('x')==2

def test_read_line():
    import io
    from unittest.mock import Mock
    client=Mock()
    client.get_object.side_effect=lambda **kwargs:{'Body':io.BytesIO(b'a\nb\n')}
    disk=S3Storage('bucket',client=client)
    assert disk.read_line('x',1)=='b'

def test_is_empty_file():
    import io
    from unittest.mock import Mock
    client=Mock()
    client.get_object.side_effect=lambda **kwargs:{'Body':io.BytesIO(b'a\nb\n')}
    disk=S3Storage('bucket',client=client)
    disk.size=lambda name:0
    assert disk.is_empty_file('x')

def test_same_content():
    import io
    from unittest.mock import Mock
    client=Mock()
    client.get_object.side_effect=lambda **kwargs:{'Body':io.BytesIO(b'a\nb\n')}
    disk=S3Storage('bucket',client=client)
    disk.size=lambda name:4
    assert disk.same_content('x','y')
