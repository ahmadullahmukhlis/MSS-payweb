from pyweb.money_allocation import allocate_equal,allocate_named,allocate_percent,allocate_capped,allocate_minimum,allocation_valid,allocation_remainder,allocation_report,allocate_batch,allocate_units

def test_allocate_equal():
    assert allocate_equal(10,3)==(4,3,3)

def test_allocate_named():
    assert allocate_named(5,{'a':1,'b':1})=={'a':3,'b':2}

def test_allocate_percent():
    assert allocate_percent(100,[2500,7500])==(25,75)

def test_allocate_capped():
    assert allocate_capped(5,[2,3])==(2,3)

def test_allocate_minimum():
    assert allocate_minimum(9,[2,1],[1,1])==(5,4)

def test_allocation_valid():
    assert allocation_valid(-3,[-2,-1])

def test_allocation_remainder():
    assert allocation_remainder(10,[3,3])==4

def test_allocation_report():
    assert allocation_report(5,[1,1])=={'total':5,'parts':(3,2),'remainder':0}

def test_allocate_batch():
    assert allocate_batch([3,5],[1,1])==((2,1),(3,2))

def test_allocate_units():
    assert allocate_units(15,[1,1],5)==(10,5)
