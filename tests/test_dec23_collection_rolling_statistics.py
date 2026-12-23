from pyweb.collection_windows import window_variance, window_stddev, window_difference, window_product, window_frequencies, window_quantile, window_weighted_average, window_sorted, window_monotonic, window_changes

def test_window_variance():
    assert list(window_variance([1,3],2))==[1]

def test_window_stddev():
    assert list(window_stddev([1,3],2))==[1]

def test_window_difference():
    assert list(window_difference([1,3],2))==[2]

def test_window_product():
    assert list(window_product([2,3],2))==[6]

def test_window_frequencies():
    assert list(window_frequencies([1,1],2))==[{1:2}]

def test_window_quantile():
    assert list(window_quantile([1,3],2,.25))==[1.5]

def test_window_weighted_average():
    assert list(window_weighted_average([1,3],[1,3]))==[2.5]

def test_window_sorted():
    assert list(window_sorted([3,1],2))==[(1,3)]

def test_window_monotonic():
    assert list(window_monotonic([1,1,2],3))==[True]

def test_window_changes():
    assert list(window_changes([1,1,2],3))==[1]
