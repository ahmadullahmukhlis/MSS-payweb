from pyweb.config_duration_values import parse_duration, duration_range, format_duration, duration_delta, duration_from_delta, duration_fields, duration_sum, duration_multiple, duration_ceil, duration_deadline

def test_parse_duration():
    assert parse_duration('1h30m')==5400


def test_duration_range():
    assert duration_range('5m',minimum='1m',maximum='10m')==300


def test_format_duration():
    assert format_duration(90061)=='1d1h1m1s'


def test_duration_delta():
    assert duration_delta('2m').total_seconds()==120


def test_duration_from_delta():
    assert duration_from_delta(duration_delta('2m'))==120


def test_duration_fields():
    assert duration_fields({'ttl':'2h'},['ttl'])=={'ttl':7200}


def test_duration_sum():
    assert duration_sum(['1h','30m'])==5400


def test_duration_multiple():
    assert duration_multiple('1h','15m')


def test_duration_ceil():
    assert duration_ceil('61s','1m')==120


def test_duration_deadline():
    assert duration_deadline(__import__('datetime').datetime(2026,1,1,tzinfo=__import__('datetime').timezone.utc),'1h').hour==1
