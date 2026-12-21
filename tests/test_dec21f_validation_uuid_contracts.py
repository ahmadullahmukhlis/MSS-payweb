from pyweb.validation_uuid_versions import parse_uuid,canonical_uuid,uuid_version,uuid_bytes,uuid_from_bytes,uuid_batch,uuid_equal,uuid_invalid_indices,uuid_timestamp_v7,uuid_report

def test_parse_uuid():
    v='123e4567-e89b-42d3-a456-426614174000'
    assert parse_uuid(v).version==4

def test_canonical_uuid():
    v='123e4567-e89b-42d3-a456-426614174000'
    assert canonical_uuid(v.upper())==v

def test_uuid_version():
    v='123e4567-e89b-42d3-a456-426614174000'
    assert uuid_version(v)==4

def test_uuid_bytes():
    v='123e4567-e89b-42d3-a456-426614174000'
    assert len(uuid_bytes(v))==16

def test_uuid_from_bytes():
    v='123e4567-e89b-42d3-a456-426614174000'
    assert uuid_from_bytes(uuid_bytes(v))==v

def test_uuid_batch():
    v='123e4567-e89b-42d3-a456-426614174000'
    assert str(uuid_batch([v],distinct=True)[0])==v

def test_uuid_equal():
    v='123e4567-e89b-42d3-a456-426614174000'
    assert uuid_equal(v,v.upper())

def test_uuid_invalid_indices():
    v='123e4567-e89b-42d3-a456-426614174000'
    assert uuid_invalid_indices([v,'bad'])==(1,)

def test_uuid_timestamp_v7():
    v='123e4567-e89b-42d3-a456-426614174000'
    assert uuid_timestamp_v7('00000000-0000-7000-8000-000000000000').year==1970

def test_uuid_report():
    v='123e4567-e89b-42d3-a456-426614174000'
    assert uuid_report(v.upper())['is_canonical'] is False
