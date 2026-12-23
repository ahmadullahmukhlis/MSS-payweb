from pyweb.monitoring_bounded_metric_cardinality import *
def counter(): return LabelCounter(["ok","failed"])
def sample():
    c=counter();c.increment("ok");c.increment("unknown");return c

def test_label_increment_many():
    assert label_increment_many(counter(),["ok","other"])==2

def test_label_total():
    assert label_total(sample())==2

def test_label_fraction():
    assert label_fraction(sample(),"ok")==.5

def test_label_other_ratio():
    assert label_other_ratio(sample())==.5

def test_label_reset():
    assert label_reset(sample())["ok"]==1

def test_label_merge():
    assert label_total(label_merge(sample(),sample()))==4

def test_label_top():
    assert label_top(sample(),limit=1)==(("ok",1),)

def test_label_report():
    assert label_report(sample())["active"]==1

def test_label_require_cardinality():
    assert label_require_cardinality(sample(),maximum_other_ratio=.5)["total"]==2

def test_label_delta():
    assert label_delta(counter().snapshot(),sample().snapshot())["total"]==2
