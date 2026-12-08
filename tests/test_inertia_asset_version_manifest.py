from pyweb.inertia_asset_version_manifest import versioned_inertia
import pytest
def test_version():
    a=versioned_inertia({"app":{"file":"assets/app-a.js"}},"app")
    b=versioned_inertia({"app":{"file":"assets/app-b.js"}},"app")
    assert a.asset_url=="/assets/app-a.js" and a.version!=b.version
    with pytest.raises(ValueError):versioned_inertia({"app":{"file":"../app.js"}},"app")
