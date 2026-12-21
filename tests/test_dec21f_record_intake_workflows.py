from pyweb.validation_record_intake import intake_index,intake_ids,intake_count,intake_report,intake_project,intake_groups,intake_chunks,intake_transform,intake_validate,intake_compare

def test_intake_index():
    rows=[{'id':1,'qty':2},{'id':2,'qty':3}]
    policy={'required':['id'],'allowed':['id','qty'],'identity':'id'}
    assert intake_index(rows,**policy)[1]['qty']==2

def test_intake_ids():
    rows=[{'id':1,'qty':2},{'id':2,'qty':3}]
    policy={'required':['id'],'allowed':['id','qty'],'identity':'id'}
    assert intake_ids(rows,**policy)==(1,2)

def test_intake_count():
    rows=[{'id':1,'qty':2},{'id':2,'qty':3}]
    policy={'required':['id'],'allowed':['id','qty'],'identity':'id'}
    assert intake_count(rows,**policy)==2

def test_intake_report():
    rows=[{'id':1,'qty':2},{'id':2,'qty':3}]
    policy={'required':['id'],'allowed':['id','qty'],'identity':'id'}
    assert intake_report(rows,**policy)['fields']==('id','qty')

def test_intake_project():
    rows=[{'id':1,'qty':2},{'id':2,'qty':3}]
    policy={'required':['id'],'allowed':['id','qty'],'identity':'id'}
    assert intake_project(rows,['qty'],**policy)==[{'qty':2},{'qty':3}]

def test_intake_groups():
    rows=[{'id':1,'qty':2},{'id':2,'qty':3}]
    policy={'required':['id'],'allowed':['id','qty'],'identity':'id'}
    assert intake_groups(rows,'qty',**policy)[2]==[rows[0]]

def test_intake_chunks():
    rows=[{'id':1,'qty':2},{'id':2,'qty':3}]
    policy={'required':['id'],'allowed':['id','qty'],'identity':'id'}
    assert intake_chunks(rows,1,**policy)==([rows[0]],[rows[1]])

def test_intake_transform():
    rows=[{'id':1,'qty':2},{'id':2,'qty':3}]
    policy={'required':['id'],'allowed':['id','qty'],'identity':'id'}
    assert intake_transform(rows,lambda r:r['qty']*2,**policy)==(4,6)

def test_intake_validate():
    rows=[{'id':1,'qty':2},{'id':2,'qty':3}]
    policy={'required':['id'],'allowed':['id','qty'],'identity':'id'}
    assert not intake_validate([rows[0],rows[0]],**policy)

def test_intake_compare():
    rows=[{'id':1,'qty':2},{'id':2,'qty':3}]
    policy={'required':['id'],'allowed':['id','qty'],'identity':'id'}
    assert intake_compare(rows,[{'id':1,'qty':9}],**policy)=={'added':(),'removed':(2,),'changed':(1,)}
