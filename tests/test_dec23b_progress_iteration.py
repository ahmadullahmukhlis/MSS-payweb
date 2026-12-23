from pyweb.cli_progress import *
from io import StringIO
def test_progress_remaining():
    assert progress_remaining(Progress(3, stream=StringIO())) == 3

def test_progress_fraction():
    assert progress_fraction(Progress(0, stream=StringIO())) == 1.0

def test_progress_report():
    assert progress_report(Progress(4, stream=StringIO()))["remaining"] == 4

def test_progress_advance_to():
    with Progress(3, stream=StringIO()) as progress:
        assert progress_advance_to(progress, 2)["completed"] == 2

def test_progress_assert_complete():
    assert progress_assert_complete(Progress(0, stream=StringIO()))["fraction"] == 1.0

def test_progress_iter():
    assert list(progress_iter([1, 2], 2, stream=StringIO())) == [1, 2]

def test_progress_map():
    assert progress_map(str, [1, 2], 2, stream=StringIO()) == ["1", "2"]

def test_progress_each():
    assert progress_each(lambda x: None, [1], 1, stream=StringIO()) == 1

def test_progress_chunks():
    assert list(progress_chunks(range(3), 3, 2, stream=StringIO())) == [(0, 1), (2,)]

def test_progress_run():
    assert progress_run([lambda: 42], stream=StringIO()) == [42]
