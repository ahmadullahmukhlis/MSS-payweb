from fractions import Fraction
from pyweb.collection_rolling_distinct import RollingDistinct
def d():
    x=RollingDistinct(3);x.extend("aab");return x
def test_push():
    x=d();assert x.push("c")==3 and x.push("c")==2
def test_extend(): assert RollingDistinct(2).extend("aab")== (1,1,2)
def test_distinct(): assert d().distinct()==2
def test_size(): assert d().size()==3
def test_full(): assert d().full()
def test_count(): assert d().count("a")==2
def test_values(): assert d().values()==("a","a","b")
def test_frequencies(): assert d().frequencies()=={"a":2,"b":1}
def test_diversity(): assert d().diversity()==Fraction(2,3)
def test_clear():
    x=d();x.clear();assert x.size()==x.distinct()==0
