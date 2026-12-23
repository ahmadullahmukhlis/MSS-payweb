import pytest
from pyweb import support_json_merge_patch_contract as p

def test_guarded_patches():
    target={"version":1,"a":{"x":1,"y":2},"id":3}
    patch={"a":{"x":2}}
    assert p.patch_touches(patch,["a"])
    assert not p.patch_touches(patch,["id"])
    assert p.patch_require_paths(patch,[("a",)])==patch
    assert p.patch_forbid_paths(patch,[("id",)])==patch
    assert p.patch_changed_roots(target,patch)==("a",)
    assert p.patch_preview(target,patch)["after"]["a"]=={"x":2,"y":2}
    assert p.patch_if_version(target,patch,1)["version"]==2
    assert p.patch_validate_result(target,patch,lambda r:r["id"]==3)["a"]["x"]==2
    assert p.patch_require_nonempty(patch)==patch
    assert p.patch_apply_limited({},[{"a":1},{"b":2}])=={"a":1,"b":2}
    assert p.patch_require_preserved(target,patch,["id"])["id"]==3
    with pytest.raises(ValueError): p.patch_if_version(target,{"version":9},1)
    with pytest.raises(ValueError): p.patch_require_paths(patch,[("id",)])
    with pytest.raises(ValueError): p.patch_require_preserved(target,{"id":None},["id"])
    with pytest.raises(ValueError): p.patch_validate_result(target,patch,lambda r:False)
    with pytest.raises(ValueError): p.patch_apply_limited({},[{},{}],maximum=1)
