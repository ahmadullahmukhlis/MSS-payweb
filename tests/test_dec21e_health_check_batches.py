from pyweb.health_registry import HealthChecks

def test_register_many():
    h=HealthChecks().register('db',lambda:True).register('mail',lambda:False,critical=False)
    assert h.register_many({'cache':lambda:True}).has('cache')

def test_replace():
    h=HealthChecks().register('db',lambda:True).register('mail',lambda:False,critical=False)
    assert not h.replace('db',lambda:False).ready()

def test_set_critical():
    h=HealthChecks().register('db',lambda:True).register('mail',lambda:False,critical=False)
    assert not h.set_critical('mail',True).ready()

def test_critical_names():
    h=HealthChecks().register('db',lambda:True).register('mail',lambda:False,critical=False)
    assert h.critical_names()==('db',)

def test_optional_names():
    h=HealthChecks().register('db',lambda:True).register('mail',lambda:False,critical=False)
    assert h.optional_names()==('mail',)

def test_forget_many():
    h=HealthChecks().register('db',lambda:True).register('mail',lambda:False,critical=False)
    assert h.forget_many(['db','unknown'])==1

def test_failed_names():
    h=HealthChecks().register('db',lambda:True).register('mail',lambda:False,critical=False)
    assert h.failed_names()==('mail',)

def test_summary():
    h=HealthChecks().register('db',lambda:True).register('mail',lambda:False,critical=False)
    assert h.summary()=={'total':2,'passing':1,'critical_failures':0,'optional_failures':1}

def test_check():
    h=HealthChecks().register('db',lambda:True).register('mail',lambda:False,critical=False)
    assert h.check('db')

def test_selected_response():
    h=HealthChecks().register('db',lambda:True).register('mail',lambda:False,critical=False)
    assert h.selected_response(['db']).status_code==200
