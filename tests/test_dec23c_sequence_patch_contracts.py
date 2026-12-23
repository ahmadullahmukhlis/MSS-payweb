from pyweb.collection_sequence_diff import *
import pytest
def test_sequence_patch():
    assert sequence_patch([1,2],[1,3])==({"start":1,"end":2,"old":[2],"new":[3]},)

def test_validate_sequence_patch():
    assert validate_sequence_patch([1,2],sequence_patch([1,2],[1,3]))==2

def test_apply_sequence_patch():
    assert apply_sequence_patch([1,2],sequence_patch([1,2],[1,3]))==[1,3]

def test_invert_sequence_patch():
    assert apply_sequence_patch([1,3],invert_sequence_patch([1,2],sequence_patch([1,2],[1,3])))==[1,2]

def test_compose_sequence_patches():
    assert apply_sequence_patch([1],compose_sequence_patches([1],sequence_patch([1],[2]),sequence_patch([2],[3])))==[3]

def test_sequence_patch_summary():
    assert sequence_patch_summary([1],sequence_patch([1],[2]))=={"operations":1,"removed":1,"inserted":1}

def test_sequence_patch_conflicts():
    assert sequence_patch_conflicts([3],sequence_patch([1],[2]))

def test_sequence_patch_require_limit():
    assert sequence_patch_require_limit([1],sequence_patch([1],[2]),maximum_changes=2)["operations"]==1

def test_sequence_patch_digest():
    assert len(sequence_patch_digest([1],sequence_patch([1],[2])))==64

def test_sequence_apply_verified():
    assert sequence_apply_verified([1],sequence_patch([1],[2]),sequence_patch_digest([1],sequence_patch([1],[2])))==[2]
