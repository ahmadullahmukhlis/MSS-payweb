from pyweb.collection_sequence_diff import *

def test_sequence_changes():
    assert sequence_changes([1],[2]) == [('replace',0,1,0,1)]


def test_sequence_similarity():
    assert sequence_similarity([1,2],[1,3]) == 0.5


def test_sequence_insertions():
    assert sequence_insertions([1],[1,2]) == [[2]]


def test_sequence_deletions():
    assert sequence_deletions([1,2],[1]) == [[2]]


def test_sequence_replacements():
    assert sequence_replacements([1],[2]) == [([1],[2])]


def test_sequence_equal_blocks():
    assert sequence_equal_blocks([1,2],[1,3]) == [[1]]


def test_sequence_changed():
    assert sequence_changed([1],[1]) == False


def test_sequence_edit_span():
    assert sequence_edit_span([1],[2,3]) == 2


def test_sequence_common_count():
    assert sequence_common_count([1,2],[1,3]) == 1


def test_sequence_apply():
    assert sequence_apply([1,2],[1,3,4]) == [1,3,4]
