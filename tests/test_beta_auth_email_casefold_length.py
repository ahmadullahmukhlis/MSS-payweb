import pytest
from pydantic import ValidationError
from pyweb.auth import Credentials,SessionCredentials


@pytest.mark.parametrize("schema",[Credentials,SessionCredentials])
def test_normalized_email_length_checked_before_authentication(schema):
    password="valid-password-123"
    oversized="ß"*125+"@example.org"
    assert len(oversized)<254
    assert len(oversized.casefold())>254
    with pytest.raises(ValidationError,match="Normalized email exceeds maximum length"):
        schema(email=oversized,password=password)
    assert schema(email="Ada@example.org",password=password).email=="Ada@example.org"
    boundary="ß"*121+"@example.org"
    assert len(boundary.casefold())==254
    assert schema(email=boundary,password=password).email==boundary
