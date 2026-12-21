from pyweb.maintenance import Maintenance

def test_is_up():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as root:
        m=Maintenance(root)
        assert m.is_up()

def test_retry_after():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as root:
        m=Maintenance(root)
        assert m.retry_after() is None

def test_status_at():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as root:
        m=Maintenance(root)
        assert m.status_at(__import__('datetime').datetime.now(__import__('datetime').timezone.utc))['active'] is False

def test_is_down_at():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as root:
        m=Maintenance(root)
        assert not m.is_down_at(__import__('datetime').datetime.now(__import__('datetime').timezone.utc))

def test_down_until():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as root:
        m=Maintenance(root)
        assert (m.down_until(__import__('datetime').datetime.now(__import__('datetime').timezone.utc)+__import__('datetime').timedelta(minutes=1)) or True) and m.is_down()

def test_response_headers():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as root:
        m=Maintenance(root)
        assert (m.down(42) or True) and m.response_headers()['Retry-After']=='42'

def test_http_response():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as root:
        m=Maintenance(root)
        assert (m.down() or True) and m.http_response().status_code==503

def test_require_up():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as root:
        m=Maintenance(root)
        assert m.require_up() is None

def test_websocket_close():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as root:
        m=Maintenance(root)
        assert (m.down() or True) and m.websocket_close()['code']==1013

def test_status_payload():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as root:
        m=Maintenance(root)
        assert m.status_payload()=={'available':True,'retry_after':None}
