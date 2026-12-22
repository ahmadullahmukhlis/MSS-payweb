from pyweb import cache_hit_statistics as m
from fractions import Fraction
import pytest
S=m.CacheStatistics
rows={'a':S(9,1),'b':S(2,8)}

def test_statistics_exact_rate():
    assert m.statistics_exact_rate(S(1,2))==Fraction(1,3)

def test_statistics_window():
    assert m.statistics_window({'a':S(1,1)},{'a':S(3,2)})=={'a':S(2,1)}

def test_statistics_miss_budget():
    assert m.statistics_miss_budget(S(9,1),0.8)==1

def test_statistics_window_report():
    assert m.statistics_window_report({'a':S()},{'a':S(9,1)},0.8)['samples']=={'a':10}

def test_statistics_require_target():
    assert m.statistics_require_target({'a':S(9,1)},0.8)['global']['hits']==9

def test_statistics_target_transitions():
    assert m.statistics_target_transitions({'a':S(9,1)},{'a':S(1,9)},0.8)['regressed']==('a',)

def test_statistics_miss_contributors():
    assert m.statistics_miss_contributors(rows)['b']==Fraction(8,9)

def test_statistics_merge_fleets():
    assert m.statistics_merge_fleets(rows,rows)['a']==S(18,2)

def test_statistics_error_budget_report():
    assert m.statistics_error_budget_report(rows,0.8)['b']==-6

def test_statistics_window_require_target():
    assert m.statistics_window_require_target({'a':S()},{'a':S(9,1)},0.8)['global']['hits']==9

def test_low_samples_denied():
    with pytest.raises(RuntimeError): m.statistics_require_target({'a':S()},0.8)
