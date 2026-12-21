from pyweb.config_port_values import parse_port_list, parse_port_spec, format_port_spec, port_allowed, require_port, port_intersection, port_exclusion, port_fields, port_collisions, allocate_ports


def test_parse_port_list():
    assert parse_port_list('80, 443')==(80,443)


def test_parse_port_spec():
    assert parse_port_spec('80,90-92')==(80,90,91,92)


def test_format_port_spec():
    assert format_port_spec([80,81,443])=='80-81,443'


def test_port_allowed():
    assert port_allowed(81,'80-82')


def test_require_port():
    assert require_port(443,'443')==443


def test_port_intersection():
    assert port_intersection('80-82','81-83')==(81,82)


def test_port_exclusion():
    assert port_exclusion('80-82','81')==(80,82)


def test_port_fields():
    assert port_fields({'web':'80','tls':443},['web','tls'],distinct=True)=={'web':80,'tls':443}


def test_port_collisions():
    assert port_collisions({'a':80,'b':'80'})=={80:('a','b')}


def test_allocate_ports():
    assert allocate_ports('80-83',used=[80],count=2)==(81,82)
