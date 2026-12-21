from pyweb.queue_fair_dispatch_plan import validate_backlogs, weighted_dispatch, dispatch_counts, remaining_backlogs, capacity_dispatch, dispatch_batches, dispatch_report, restricted_dispatch, dispatch_with_reservations, dispatch_coverage

def test_validate_backlogs():
    assert validate_backlogs({'a':2})=={'a':2}


def test_weighted_dispatch():
    assert weighted_dispatch({'a':3,'b':2},{'a':2,'b':1},limit=4)==('a','a','b','a')


def test_dispatch_counts():
    assert dispatch_counts(['a','b','a'])=={'a':2,'b':1}


def test_remaining_backlogs():
    assert remaining_backlogs({'a':2},['a'])=={'a':1}


def test_capacity_dispatch():
    assert capacity_dispatch({'a':3},slots=2,running=1)==('a',)


def test_dispatch_batches():
    assert dispatch_batches({'a':3},batch_size=2,limit=3)==(('a','a'),('a',))


def test_dispatch_report():
    assert dispatch_report({'a':3},['a'])['remaining']=={'a':2}


def test_restricted_dispatch():
    assert restricted_dispatch({'a':2,'b':1},['b'],limit=2)==('b',)


def test_dispatch_with_reservations():
    assert dispatch_with_reservations({'a':2,'b':2},{'b':1},limit=2)==('b','a')


def test_dispatch_coverage():
    assert dispatch_coverage({'a':2},['a'])==.5
