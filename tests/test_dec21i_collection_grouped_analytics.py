from pyweb.collection_analysis import count_by, sum_by, average_by, min_by_group, max_by_group, group_transform, group_index, group_top, group_percentages, group_merge

def test_count_by():
    assert count_by([1,2,3],lambda v:v%2)=={1:2,0:1}


def test_sum_by():
    assert sum_by([1,2,3],lambda v:v%2,lambda v:v)=={1:4,0:2}


def test_average_by():
    assert average_by([1,3],lambda v:0,lambda v:v)=={0:2}


def test_min_by_group():
    assert min_by_group([3,1,2],lambda v:v%2,lambda v:v)=={1:1,0:2}


def test_max_by_group():
    assert max_by_group([1,3,2],lambda v:v%2,lambda v:v)=={1:3,0:2}


def test_group_transform():
    assert group_transform([1,2],lambda v:0,sum)=={0:3}


def test_group_index():
    assert group_index([1,2],lambda v:0,lambda v:v)=={0:{1:1,2:2}}


def test_group_top():
    assert group_top([1,2],lambda v:0,lambda v:v,limit=1)=={0:[2]}


def test_group_percentages():
    assert group_percentages([1,2],lambda v:v)=={1:.5,2:.5}


def test_group_merge():
    assert group_merge({'a':[1]},{'a':[2]})=={'a':[1,2]}
