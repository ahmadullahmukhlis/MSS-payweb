import pytest
from pyweb.collection_sequence_diff import sequence_patch,sequence_bound_patch_digest,sequence_apply_bound_patch

def test_full_snapshot_binding():
    before=["a","b","c"]
    patch=sequence_patch(before,["a","x","c"])
    digest=sequence_bound_patch_digest(before,patch)
    assert sequence_apply_bound_patch(before,patch,digest)==["a","x","c"]
    with pytest.raises(ValueError):sequence_apply_bound_patch(["z","b","c"],patch,digest)
    with pytest.raises(ValueError):sequence_apply_bound_patch(before,patch,"0"*64)

def test_noop_still_binds_base():
    digest=sequence_bound_patch_digest([1],())
    with pytest.raises(ValueError):sequence_apply_bound_patch([2],(),digest)
