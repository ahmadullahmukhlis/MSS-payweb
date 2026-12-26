import pytest
from pyweb.collection_bounded_matrix import IntegerMatrix
def m(): return IntegerMatrix([[1,2],[3,4]])
def test_shape(): assert m().shape()==(2,2)
def test_rows(): assert m().rows()==((1,2),(3,4))
def test_row(): assert m().row(1)==(3,4)
def test_column(): assert m().column(0)==(1,3)
def test_transpose(): assert m().transpose()==((1,3),(2,4))
def test_row_totals(): assert m().row_totals()==(3,7)
def test_column_totals(): assert m().column_totals()==(4,6)
def test_total(): assert m().total()==10
def test_diagonal(): assert m().diagonal()==(1,4)
def test_add():
    assert m().add(m()).rows()==((2,4),(6,8))
    with pytest.raises(ValueError): IntegerMatrix([[1],[1,2]])
