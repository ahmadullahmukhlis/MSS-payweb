from pyweb import collection_analysis as m

rows=[('a',1),('a',3),('b',2)]
k=lambda x:x[0]
v=lambda x:x[1]

def test_group_median():
    assert m.group_median(rows,k,v) == {'a':2,'b':2}

def test_group_range():
    assert m.group_range(rows,k,v) == {'a':2,'b':0}

def test_group_distinct_counts():
    assert m.group_distinct_counts(rows+[('a',1)],k,v) == {'a':2,'b':1}

def test_group_modes():
    assert m.group_modes(rows+[('a',1)],k,v) == {'a':[1],'b':[2]}

def test_group_any():
    assert m.group_any(rows,k,lambda x:v(x)>2) == {'a':True,'b':False}

def test_group_all():
    assert m.group_all(rows,k,lambda x:v(x)>1) == {'a':False,'b':True}

def test_group_first():
    assert m.group_first(rows,k) == {'a':('a',1),'b':('b',2)}

def test_group_last():
    assert m.group_last(rows,k) == {'a':('a',3),'b':('b',2)}

def test_group_bottom():
    assert m.group_bottom(rows,k,v,limit=1) == {'a':[('a',1)],'b':[('b',2)]}

def test_group_filter():
    assert m.group_filter(rows,k,lambda k,g:len(g)>1) == {'a':[('a',1),('a',3)]}
