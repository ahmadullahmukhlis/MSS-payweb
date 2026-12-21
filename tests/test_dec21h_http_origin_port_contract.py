from pyweb.http_forwarded_port import origin_parts, canonical_origin, same_origin, origin_with_port, origin_with_scheme, origin_inventory, origin_allowed, origin_require, origin_changes, origin_port_groups

def test_origin_parts():
    assert origin_parts('https://EXAMPLE.com:443')==('https','example.com',443)


def test_canonical_origin():
    assert canonical_origin('https://EXAMPLE.com:443/')=='https://example.com'


def test_same_origin():
    assert same_origin('http://a.test','http://a.test:80')


def test_origin_with_port():
    assert origin_with_port('https://a.test',8443)=='https://a.test:8443'


def test_origin_with_scheme():
    assert origin_with_scheme('http://a.test:8080','https')=='https://a.test'


def test_origin_inventory():
    assert origin_inventory(['http://a.test','http://a.test:80'])==('http://a.test',)


def test_origin_allowed():
    assert not origin_allowed('https://evil.test',['https://a.test'])


def test_origin_require():
    assert origin_require('https://a.test:443',['https://a.test'])=='https://a.test'


def test_origin_changes():
    assert origin_changes(['https://a.test'],['https://b.test'])['added']==('https://b.test',)


def test_origin_port_groups():
    assert origin_port_groups(['https://a.test'])=={443:('https://a.test',)}
