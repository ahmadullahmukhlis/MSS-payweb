from pyweb.storage_manifest_delta_report import delta_uploads,delta_removals,delta_transfer_bytes,delta_reclaimed_bytes,delta_is_empty,delta_plan,require_transfer_budget,delta_batches,delta_conflicts,delta_merge

def test_delta_uploads():
    a={'a':{'size':1,'sha256':'a'*64},'old':{'size':2,'sha256':'b'*64}}
    b={'a':{'size':3,'sha256':'c'*64},'new':{'size':4,'sha256':'d'*64}}
    assert delta_uploads(a,b)==('a','new')

def test_delta_removals():
    a={'a':{'size':1,'sha256':'a'*64},'old':{'size':2,'sha256':'b'*64}}
    b={'a':{'size':3,'sha256':'c'*64},'new':{'size':4,'sha256':'d'*64}}
    assert delta_removals(a,b)==('old',)

def test_delta_transfer_bytes():
    a={'a':{'size':1,'sha256':'a'*64},'old':{'size':2,'sha256':'b'*64}}
    b={'a':{'size':3,'sha256':'c'*64},'new':{'size':4,'sha256':'d'*64}}
    assert delta_transfer_bytes(a,b)==7

def test_delta_reclaimed_bytes():
    a={'a':{'size':1,'sha256':'a'*64},'old':{'size':2,'sha256':'b'*64}}
    b={'a':{'size':3,'sha256':'c'*64},'new':{'size':4,'sha256':'d'*64}}
    assert delta_reclaimed_bytes(a,b)==3

def test_delta_is_empty():
    a={'a':{'size':1,'sha256':'a'*64},'old':{'size':2,'sha256':'b'*64}}
    b={'a':{'size':3,'sha256':'c'*64},'new':{'size':4,'sha256':'d'*64}}
    assert delta_is_empty(a,a)

def test_delta_plan():
    a={'a':{'size':1,'sha256':'a'*64},'old':{'size':2,'sha256':'b'*64}}
    b={'a':{'size':3,'sha256':'c'*64},'new':{'size':4,'sha256':'d'*64}}
    assert delta_plan(a,b)['net_bytes']==4

def test_require_transfer_budget():
    a={'a':{'size':1,'sha256':'a'*64},'old':{'size':2,'sha256':'b'*64}}
    b={'a':{'size':3,'sha256':'c'*64},'new':{'size':4,'sha256':'d'*64}}
    assert require_transfer_budget(a,b,max_bytes=7)['transfer_bytes']==7

def test_delta_batches():
    a={'a':{'size':1,'sha256':'a'*64},'old':{'size':2,'sha256':'b'*64}}
    b={'a':{'size':3,'sha256':'c'*64},'new':{'size':4,'sha256':'d'*64}}
    assert delta_batches(a,b,batch_size=1)==(('a',),('new',))

def test_delta_conflicts():
    a={'a':{'size':1,'sha256':'a'*64},'old':{'size':2,'sha256':'b'*64}}
    b={'a':{'size':3,'sha256':'c'*64},'new':{'size':4,'sha256':'d'*64}}
    assert delta_conflicts(a,b,{'a':{'size':5,'sha256':'e'*64},'old':a['old']})==('a',)

def test_delta_merge():
    a={'a':{'size':1,'sha256':'a'*64},'old':{'size':2,'sha256':'b'*64}}
    b={'a':{'size':3,'sha256':'c'*64},'new':{'size':4,'sha256':'d'*64}}
    assert delta_merge(a,b,a)==b
