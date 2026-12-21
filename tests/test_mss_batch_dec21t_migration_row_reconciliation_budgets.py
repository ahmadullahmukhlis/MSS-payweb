from pyweb import database_migration_table_row_contract as m
import pytest
before={'a':10,'b':5}
after={'a':12,'b':4}

def test_count_total():
    assert m.count_total(before)==15

def test_count_growth():
    assert m.count_growth(before,after)=={'a':2}

def test_count_losses():
    assert m.count_losses(before,after)=={'b':1}

def test_count_unchanged():
    assert m.count_unchanged(before,before)==('a','b')

def test_require_no_row_loss():
    assert m.require_no_row_loss(before,before)=={'a':0,'b':0}

def test_count_loss_budget():
    assert m.count_loss_budget(before,after,1)=={'b':1}

def test_count_growth_budget():
    assert m.count_growth_budget(before,after,2)=={'a':2}

def test_count_retention():
    assert m.count_retention(before,after)['b'].numerator==4 and m.count_retention(before,after)['b'].denominator==5

def test_count_reconciliation_summary():
    assert m.count_reconciliation_summary(before,after)=={'before':15,'after':16,'growth':2,'loss':1}

def test_count_require_total():
    assert m.count_require_total(before,minimum=15,maximum=15)==15
