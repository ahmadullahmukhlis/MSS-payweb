from copy import deepcopy
import pytest
from pyweb.shared_ui import angular_public_assets


def config(options,configurations):
    return {"projects":{"pyweb":{"architect":{"build":{"options":options,"configurations":configurations}}}}}


def test_invalid_later_angular_asset_inventory_does_not_modify_base():
    data=config({},{"production":{"assets":[]}, "development":{"assets":"invalid"}})
    before=deepcopy(data)
    with pytest.raises(ValueError,match="Invalid Angular assets configuration"):
        angular_public_assets(data)
    assert data==before


def test_angular_asset_repair_updates_each_explicit_inventory_once():
    data=config({},{"production":{"assets":[]},"development":{}})
    assert angular_public_assets(data)
    assert not angular_public_assets(data)
    build=data["projects"]["pyweb"]["architect"]["build"]
    expected=[{"glob":"**/*","input":"public","output":"/"}]
    assert build["options"]["assets"]==expected
    assert build["configurations"]["production"]["assets"]==expected
    assert build["configurations"]["development"]=={}
