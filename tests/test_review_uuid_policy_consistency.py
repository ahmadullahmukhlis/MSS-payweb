import pytest
from pyweb.validation_uuid_versions import valid_uuid

@pytest.mark.parametrize("options",[{"versions":[True]},{"versions":None},{"canonical":1}])
def test_invalid_uuid_policy(options):
    with pytest.raises(ValueError):valid_uuid("bad",**options)
