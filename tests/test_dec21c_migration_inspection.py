from pyweb.migrations import Migrator

def test_pending():
    migrator=Migrator(None)
    migrator.status=lambda:[('001_a.py',True),('002_b.py',False)]
    migrator.history=lambda:['001_a.py']
    assert migrator.pending()==('002_b.py',)

def test_applied():
    migrator=Migrator(None)
    migrator.status=lambda:[('001_a.py',True),('002_b.py',False)]
    migrator.history=lambda:['001_a.py']
    assert migrator.applied()==('001_a.py',)

def test_pending_count():
    migrator=Migrator(None)
    migrator.status=lambda:[('001_a.py',True),('002_b.py',False)]
    migrator.history=lambda:['001_a.py']
    assert migrator.pending_count()==1

def test_applied_count():
    migrator=Migrator(None)
    migrator.status=lambda:[('001_a.py',True),('002_b.py',False)]
    migrator.history=lambda:['001_a.py']
    assert migrator.applied_count()==1

def test_has_pending():
    migrator=Migrator(None)
    migrator.status=lambda:[('001_a.py',True),('002_b.py',False)]
    migrator.history=lambda:['001_a.py']
    assert migrator.has_pending()

def test_is_applied():
    migrator=Migrator(None)
    migrator.status=lambda:[('001_a.py',True),('002_b.py',False)]
    migrator.history=lambda:['001_a.py']
    assert migrator.is_applied('001_a.py')

def test_next_pending():
    migrator=Migrator(None)
    migrator.status=lambda:[('001_a.py',True),('002_b.py',False)]
    migrator.history=lambda:['001_a.py']
    assert migrator.next_pending()=='002_b.py'

def test_last_applied():
    migrator=Migrator(None)
    migrator.status=lambda:[('001_a.py',True),('002_b.py',False)]
    migrator.history=lambda:['001_a.py']
    assert migrator.last_applied()=='001_a.py'

def test_missing_applied_files():
    migrator=Migrator(None)
    migrator.status=lambda:[('001_a.py',True),('002_b.py',False)]
    migrator.history=lambda:['001_a.py']
    assert migrator.missing_applied_files()==()

def test_inventory():
    migrator=Migrator(None)
    migrator.status=lambda:[('001_a.py',True),('002_b.py',False)]
    migrator.history=lambda:['001_a.py']
    assert migrator.inventory()=={'total':2,'applied':1,'pending':1}
