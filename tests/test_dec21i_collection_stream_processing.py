from pyweb.collection_windows import batch_exact, batch_padded, window_transform, window_sum, window_average, split_at, take_every, batch_indexed, stream_zip_longest, bounded_collect

def test_batch_exact():
    assert list(batch_exact([1,2],2))==[(1,2)]


def test_batch_padded():
    assert list(batch_padded([1,2,3],2,fill=0))==[(1,2),(3,0)]


def test_window_transform():
    assert list(window_transform([1,2,3],2,sum))==[3,5]


def test_window_sum():
    assert list(window_sum([1,2,3],2))==[3,5]


def test_window_average():
    assert list(window_average([1,2,3],2))==[1.5,2.5]


def test_split_at():
    assert split_at([1,2],1)[0]==(1,)


def test_take_every():
    assert list(take_every(range(5),2,offset=1))==[1,3]


def test_batch_indexed():
    assert list(batch_indexed([1,2],1))==[(0,(1,)),(1,(2,))]


def test_stream_zip_longest():
    assert list(stream_zip_longest([1],[2,3],fill=0))==[(1,2),(0,3)]


def test_bounded_collect():
    assert bounded_collect([1,2],maximum=2)==[1,2]
