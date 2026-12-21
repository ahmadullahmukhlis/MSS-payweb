from pyweb.money_minor import Money

def test_is_zero():
    assert Money(0,'USD').is_zero() == True

def test_is_positive():
    assert Money(1,'USD').is_positive() == True

def test_is_negative():
    assert Money(-1,'USD').is_negative() == True

def test_absolute():
    assert Money(-4,'USD').absolute() == Money(4,'USD')

def test_multiply():
    assert Money(101,'USD').multiply('1.5') == Money(152,'USD')

def test_divide():
    assert Money(105,'USD').divide(2) == Money(52,'USD')

def test_discount():
    assert Money(1000,'USD').discount(15) == Money(850,'USD')

def test_tax():
    assert Money(1000,'USD').tax(15) == Money(150,'USD')

def test_inclusive_tax():
    assert Money(1200,'USD').inclusive_tax(20) == Money(200,'USD')

def test_format():
    assert Money(1234,'USD').format() == 'USD 12.34'
