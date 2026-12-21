from pyweb.cache_generation_tracker import GenerationTracker

def test_current_many():
    g=GenerationTracker();g.advance('a')
    assert g.current_many(['a','b'])=={'a':1,'b':0}

def test_advance_many():
    g=GenerationTracker();g.advance('a')
    assert g.advance_many(['a','b'])=={'a':2,'b':1}

def test_matches_many():
    g=GenerationTracker();g.advance('a')
    assert g.matches_many({'a':1,'b':0})

def test_advance_if_all_current():
    g=GenerationTracker();g.advance('a')
    assert g.advance_if_all_current({'a':1,'b':0})=={'a':2,'b':1}

def test_changed():
    g=GenerationTracker();g.advance('a')
    assert g.changed({'a':0,'b':0})==('a',)

def test_snapshot():
    g=GenerationTracker();g.advance('a')
    assert g.snapshot()=={'a':1}

def test_namespaces():
    g=GenerationTracker();g.advance('a')
    assert g.namespaces()==('a',)

def test_count():
    g=GenerationTracker();g.advance('a')
    assert g.count()==1

def test_advance_to():
    g=GenerationTracker();g.advance('a')
    assert g.advance_to('a',5)==5 and g.advance_to('a',2)==5

def test_advance_all():
    g=GenerationTracker();g.advance('a')
    assert g.advance_all()=={'a':2}
