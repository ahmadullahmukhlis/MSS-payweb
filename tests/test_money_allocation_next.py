from pyweb.money_allocation import *

def test_behavior():
    assert allocate_minor(10,[1,1,1])==(4,3,3)
    assert allocate_minor(-10,[1,1,1])==(-4,-3,-3)
    assert allocate_minor(5,[0,1])==(0,5)
    assert allocate_minor(0,[1,2])==(0,0)
    assert sum(allocate_minor(100,[1,2,3]))==100
