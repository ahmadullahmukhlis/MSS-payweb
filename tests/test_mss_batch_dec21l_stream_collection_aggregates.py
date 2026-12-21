from pyweb import collection_windows as m
from itertools import count, islice

def test_window_min():
    assert list(m.window_min([3,1,4],2)) == [1,1]

def test_window_max():
    assert list(m.window_max([3,1,4],2)) == [3,4]

def test_window_median():
    assert list(m.window_median([1,5,3],2)) == [3,4]

def test_window_range():
    assert list(m.window_range([1,5,3],2)) == [4,2]

def test_window_count():
    assert list(m.window_count([1,2,4],2,lambda x:x%2==0)) == [1,2]

def test_window_all():
    assert list(m.window_all([1,2,4],2,lambda x:x%2==0)) == [False,True]

def test_window_any():
    assert list(m.window_any([1,3,4],2,lambda x:x%2==0)) == [False,True]

def test_window_distinct_count():
    assert list(m.window_distinct_count([1,1,3],2)) == [1,2]

def test_window_first():
    assert list(m.window_first([1,2,3],2)) == [1,2]

def test_window_last():
    assert list(m.window_last([1,2,3],2)) == [2,3]

def test_stream_is_lazy():
    assert list(islice(m.window_max(count(),3),3)) == [2,3,4]
