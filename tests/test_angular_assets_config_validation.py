import pytest
from pyweb.shared_ui import angular_public_assets

def config(options, configurations=None):
    return {"projects":{"pyweb":{"architect":{"build":{
        "options": options, "configurations": configurations or {}
    }}}}}

@pytest.mark.parametrize("data", [None, {}, config([]), config({}, {"production": None})])
def test_invalid_configuration(data):
    with pytest.raises(ValueError):
        angular_public_assets(data)

@pytest.mark.parametrize("entry", [{"glob":"**/*","input":None}, {"glob":"**/*","input":"public","output":5}])
def test_malformed_asset_entry_does_not_prevent_public_asset(entry):
    data = config({"assets":[entry]})
    assert angular_public_assets(data)
    assert not angular_public_assets(data)
