from pyweb.collections import Collection

def test_map_indexed():
    c=Collection([1,2,3])
    assert c.map_indexed(lambda i,v:i+v).all()==[1,3,5]

def test_filter_indexed():
    c=Collection([1,2,3])
    assert c.filter_indexed(lambda i,v:i%2==0).all()==[1,3]

def test_scan():
    c=Collection([1,2,3])
    assert c.scan(lambda a,b:a+b,0).all()==[1,3,6]

def test_partition_at():
    c=Collection([1,2,3])
    assert tuple(x.all() for x in c.partition_at(1))==([1],[2,3])

def test_replace_at():
    c=Collection([1,2,3])
    assert c.replace_at(1,8).all()==[1,8,3]

def test_insert_at():
    c=Collection([1,2,3])
    assert c.insert_at(1,8).all()==[1,8,2,3]

def test_remove_at():
    c=Collection([1,2,3])
    assert c.remove_at(1).all()==[1,3]

def test_rotate():
    c=Collection([1,2,3])
    assert c.rotate(-1).all()==[3,1,2]

def test_pairwise():
    c=Collection([1,2,3])
    assert c.pairwise().all()==[(1,2),(2,3)]

def test_window_sums():
    c=Collection([1,2,3])
    assert c.window_sums(2).all()==[3,5]
