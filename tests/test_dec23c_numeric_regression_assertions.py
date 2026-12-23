from pyweb.testing_numeric_tolerance import *
import pytest

def test_assert_strict_increasing():
    assert assert_strict_increasing([1,2]) is None

def test_assert_matrix_close():
    assert assert_matrix_close([[1,2]],[[1,2]]) is None

def test_assert_mean_close():
    assert assert_mean_close([1,3],2) is None

def test_assert_variance_close():
    assert assert_variance_close([1,3],1) is None

def test_assert_ratio_close():
    assert assert_ratio_close(1,2,.5) is None

def test_assert_relative_change():
    assert assert_relative_change(10,12,.2) is None

def test_assert_l2_norm():
    assert assert_l2_norm([3,4],5) is None

def test_assert_absolute_errors():
    assert assert_absolute_errors([1,2],[1,2.1],maximum=.2) is None

def test_assert_decimal_exact():
    assert assert_decimal_exact("1.00","1") is None

def test_assert_decimal_scale():
    assert assert_decimal_scale("1.20",2) is None
