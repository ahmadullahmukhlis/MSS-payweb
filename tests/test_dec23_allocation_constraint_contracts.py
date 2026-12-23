from pyweb.money_allocation import *

def test_allocate_bounded():
    assert allocate_bounded(10,[1,1],[0,0],[3,10])==(3,7)

def test_allocate_signed():
    assert allocate_signed(0,[0,0])==(0,0)

def test_allocation_delta():
    assert allocation_delta([2,3],[3,2])==(1,-1)

def test_allocation_transfer():
    assert allocation_transfer([3,2],0,1,2)==(1,4)

def test_allocation_bounds_valid():
    assert allocation_bounds_valid([3],[1],[4])

def test_allocate_priority():
    assert allocate_priority(5,[3,4],[1,0])==(1,4)

def test_allocate_tiers():
    assert allocate_tiers(7,[[2,2],[5]])==((2,2),(3,))

def test_allocation_basis_points():
    assert allocation_basis_points([1,3])==(2500,7500)

def test_allocate_named_bounded():
    assert allocate_named_bounded(5,{"a":1},{"a":0},{"a":5})=={"a":5}

def test_allocation_combine():
    assert allocation_combine([1,2],[3,4])==(4,6)
