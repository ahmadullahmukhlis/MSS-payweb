import pytest
from pyweb.api_json_patch import apply_json_patch,authorized_json_patch

def test_array_shift_requires_parent():
    data={"items":["a","b"]}
    rows=[{"op":"remove","path":"/items/0"}]
    with pytest.raises(PermissionError):
        apply_json_patch(data,rows,readable=[],writable=["/items/0"],structural_arrays=True)
    assert apply_json_patch(data,rows,readable=[],writable=["/items/0","/items"],structural_arrays=True)=={"items":["b"]}
    assert data=={"items":["a","b"]}

def test_replace_does_not_shift_siblings():
    assert apply_json_patch({"items":[1,2]},[{"op":"replace","path":"/items/0","value":3}],
        readable=[],writable=["/items/0"],structural_arrays=True)=={"items":[3,2]}

def test_move_requires_both_array_parents():
    data={"a":[1,2],"b":[3]}
    rows=[{"op":"move","from":"/a/0","path":"/b/-"}]
    with pytest.raises(PermissionError):
        apply_json_patch(data,rows,readable=["/a/0"],writable=["/a/0","/a","/b/-"],structural_arrays=True)
    assert apply_json_patch(data,rows,readable=["/a/0"],writable=["/a/0","/a","/b/-","/b"],
        structural_arrays=True)=={"a":[2],"b":[3,1]}

def test_parent_policy_is_additional():
    with pytest.raises(PermissionError):
        authorized_json_patch({"a":[1]},[{"op":"add","path":"/a/-","value":2}],
            actor=1,authorize=lambda a,m,p:p!="/a",readable=[],writable=["/a","/a/-"],structural_arrays=True)

def test_snapshot_rejects_nonstring_object_keys():
    with pytest.raises(ValueError):
        apply_json_patch({1:"bad"},[],readable=[],writable=[])
    with pytest.raises(ValueError):
        apply_json_patch({},[{"op":"add","path":"/a","value":{1:"bad"}}],readable=[],writable=["/a"])

def test_callback_cannot_change_original_snapshot():
    data={"a":[1]}
    writable=["/a","/a/-"]
    def policy(*args):
        data["a"].append(99)
        writable.clear()
        return True
    assert authorized_json_patch(data,[{"op":"add","path":"/a/-","value":2}],actor=1,authorize=policy,
        readable=[],writable=writable,structural_arrays=True)=={"a":[1,2]}
