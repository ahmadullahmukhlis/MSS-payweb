from pyweb.config_ip_networks import network_strings, collapse_networks, network_overlaps, require_address, network_contains, network_intersections, network_exclude, address_policy, network_address_count, network_fields


def test_network_strings():
    assert network_strings(['192.0.2.0/24'])==('192.0.2.0/24',)


def test_collapse_networks():
    assert collapse_networks(['192.0.2.0/25','192.0.2.128/25'])==('192.0.2.0/24',)


def test_network_overlaps():
    assert network_overlaps('192.0.2.0/24','192.0.2.0/25')


def test_require_address():
    assert require_address('192.0.2.1',['192.0.2.0/24'])=='192.0.2.1'


def test_network_contains():
    assert network_contains('192.0.2.0/24','192.0.2.0/25')


def test_network_intersections():
    assert network_intersections(['192.0.2.0/24'],['192.0.2.0/25'])==('192.0.2.0/25',)


def test_network_exclude():
    assert network_exclude(['192.0.2.0/24'],['192.0.2.0/25'])==('192.0.2.128/25',)


def test_address_policy():
    assert not address_policy('192.0.2.1',allowed=['192.0.2.0/24'],denied=['192.0.2.1/32'])


def test_network_address_count():
    assert network_address_count(['192.0.2.0/24','192.0.2.0/25'])==256


def test_network_fields():
    assert network_fields({'trusted':['192.0.2.0/24']},['trusted'])=={'trusted':('192.0.2.0/24',)}
