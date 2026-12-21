from pyweb.testing_cache_recording_adapter import RecordingCache
from pyweb.testing_cache_operation_sequence import cache_trace_rows, cache_trace_counts, assert_cache_read_before_write, assert_cache_no_writes, assert_cache_keys, assert_cache_max_operations, cache_trace_since, assert_cache_trace_since, cache_trace_report, assert_cache_untouched

def test_cache_trace_rows():
    c=RecordingCache({});c.operations.extend([('get','x'),('put','x')])
    assert cache_trace_rows(c)==(('get','x'),('put','x'))


def test_cache_trace_counts():
    c=RecordingCache({});c.operations.extend([('get','x'),('put','x')])
    assert cache_trace_counts(c)[('get','x')]==1


def test_assert_cache_read_before_write():
    c=RecordingCache({});c.operations.extend([('get','x'),('put','x')])
    assert assert_cache_read_before_write(c,'x')


def test_assert_cache_no_writes():
    c=RecordingCache({});c.operations.extend([('get','x'),('put','x')])
    assert assert_cache_no_writes(RecordingCache({}))


def test_assert_cache_keys():
    c=RecordingCache({});c.operations.extend([('get','x'),('put','x')])
    assert assert_cache_keys(c,'get',['x'])


def test_assert_cache_max_operations():
    c=RecordingCache({});c.operations.extend([('get','x'),('put','x')])
    assert assert_cache_max_operations(c,2)


def test_cache_trace_since():
    c=RecordingCache({});c.operations.extend([('get','x'),('put','x')])
    assert cache_trace_since(c,1)==(('put','x'),)


def test_assert_cache_trace_since():
    c=RecordingCache({});c.operations.extend([('get','x'),('put','x')])
    assert assert_cache_trace_since(c,1,[('put','x')])


def test_cache_trace_report():
    c=RecordingCache({});c.operations.extend([('get','x'),('put','x')])
    assert cache_trace_report(c)['distinct_keys']==1


def test_assert_cache_untouched():
    c=RecordingCache({});c.operations.extend([('get','x'),('put','x')])
    assert assert_cache_untouched(c,['secret'])
