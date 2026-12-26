from pyweb.config_exponential_limits import ExponentialLimits
e=ExponentialLimits(2,3,10)

def test_case_1():
    assert e.value(100)==10

def test_case_2():
    assert e.sequence(4)==(2,6,10,10)

def test_case_3():
    assert e.total(3)==18

def test_case_4():
    assert e.first_saturated()==2 and ExponentialLimits(1,1,2).first_saturated() is None

def test_case_5():
    assert not e.fits(3,17)

def test_case_6():
    assert e.admitted(3,17)==2

def test_case_7():
    assert e.remaining(2,10)==2

def test_case_8():
    assert e.peak(0)==0

def test_case_9():
    assert e.saturated(2)

def test_case_10():
    assert e.report(3,17)=={'total':18,'peak':10,'admitted':2,'remaining':0}
