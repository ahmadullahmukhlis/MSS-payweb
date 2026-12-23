from pyweb.collection_analysis import group_variance, group_stddev, group_frequencies, group_weighted_mean, group_reduce, group_distinct, group_partition, group_join, group_rank, group_quantile

def test_group_variance():
    assert group_variance([1,3],lambda x:0,lambda x:x)=={0:1}

def test_group_stddev():
    assert group_stddev([1,3],lambda x:0,lambda x:x)=={0:1}

def test_group_frequencies():
    assert group_frequencies([1,1],lambda x:0,lambda x:x)=={0:{1:2}}

def test_group_weighted_mean():
    assert group_weighted_mean([1,3],lambda x:0,lambda x:x,lambda x:x)=={0:2.5}

def test_group_reduce():
    assert group_reduce([1,2],lambda x:0,lambda a,b:a+b,0)=={0:3}

def test_group_distinct():
    assert group_distinct([1,1,2],lambda x:0,lambda x:x)=={0:[1,2]}

def test_group_partition():
    assert group_partition([1,2],lambda x:0,lambda x:x==1)=={0:([1],[2])}

def test_group_join():
    assert group_join([1,2],lambda x:0,str)=={0:'1,2'}

def test_group_rank():
    assert group_rank([1,2],lambda x:0,lambda x:x)=={0:[(1,2),(2,1)]}

def test_group_quantile():
    assert group_quantile([1,3],lambda x:0,lambda x:x,.25)=={0:1.5}
