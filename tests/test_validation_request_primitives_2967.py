import pytest
from pyweb.validation import Validator, ValidationError

@pytest.mark.parametrize(('rule', 'valid', 'invalid'), [
    ('nonempty_list', [1], []),
    ('nonblank_string', ' text ', '   '),
    ('no_whitespace', 'abc', 'a b'),
    ('single_line', 'abc', 'a\nb'),
    ('even_integer', -2, True),
    ('odd_integer', -3, 2),
    ('http_status_code', 204, 600),
    ('http_media_type', 'application/json', 'text/*'),
    ('ipv4_cidr', '192.0.2.0/24', '192.0.2.1/24'),
    ('ipv6_cidr', '2001:db8::/32', '192.0.2.0/24'),
])
def test_request_primitives(rule, valid, invalid):
    validator = Validator({'value': ['required', rule]})
    assert validator.validate({'value': valid}) == {'value': valid}
    with pytest.raises(ValidationError):
        validator.validate({'value': invalid})

def test_wrong_types_and_unexpected_parameters():
    assert Validator({'value': 'ipv6_cidr'}).fails({'value': 123})
    assert Validator({'value': 'even_integer'}).fails({'value': 2.0})
    with pytest.raises(ValueError):
        Validator({'value': 'http_status_code:200'})
