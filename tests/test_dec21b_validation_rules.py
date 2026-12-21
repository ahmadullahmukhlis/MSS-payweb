from pyweb.validation import Validator

def test_ascii_printable():
    validator=Validator({'value':'required|ascii_printable'})
    assert validator.passes({'value':'A B'})
    assert validator.fails({'value':'a\n'})

def test_http_header_name():
    validator=Validator({'value':'required|http_header_name'})
    assert validator.passes({'value':'X-Request-ID'})
    assert validator.fails({'value':'X Bad'})

def test_iso_week_date():
    validator=Validator({'value':'required|iso_week_date'})
    assert validator.passes({'value':'2020-W53-7'})
    assert validator.fails({'value':'2021-W53-7'})

def test_iso_time():
    validator=Validator({'value':'required|iso_time'})
    assert validator.passes({'value':'23:59:59'})
    assert validator.fails({'value':'24:00:00'})

def test_semver_syntax():
    validator=Validator({'value':'required|semver_syntax'})
    assert validator.passes({'value':'1.2.3-rc.1+build.2'})
    assert validator.fails({'value':'01.2.3'})

def test_iban_checksum():
    validator=Validator({'value':'required|iban_checksum'})
    assert validator.passes({'value':'GB82WEST12345698765432'})
    assert validator.fails({'value':'GB83WEST12345698765432'})

def test_luhn_checksum():
    validator=Validator({'value':'required|luhn_checksum'})
    assert validator.passes({'value':'79927398713'})
    assert validator.fails({'value':'79927398714'})

def test_isbn13_checksum():
    validator=Validator({'value':'required|isbn13_checksum'})
    assert validator.passes({'value':'9780306406157'})
    assert validator.fails({'value':'9780306406158'})

def test_latitude():
    validator=Validator({'value':'required|latitude'})
    assert validator.passes({'value':90})
    assert validator.fails({'value':90.1})

def test_longitude():
    validator=Validator({'value':'required|longitude'})
    assert validator.passes({'value':-180})
    assert validator.fails({'value':181})
