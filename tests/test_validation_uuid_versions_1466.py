from pyweb.validation_uuid_versions import valid_uuid
def test_uuid():
    v="550e8400-e29b-41d4-a716-446655440000"
    assert valid_uuid(v)
    assert not valid_uuid(v.upper())
    assert valid_uuid(v.upper(),canonical=False)
    assert not valid_uuid(v,versions=(1,))
    assert not valid_uuid("invalid")
