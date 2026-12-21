from pyweb.queue_latency_summary import latency_values, latency_median, latency_variance, latency_budget, latency_histogram, latency_slo, latency_trimmed_mean, latency_delta, latency_group_reports, require_latency_slo

def test_latency_values():
    assert latency_values([1,2])==(1,2)


def test_latency_median():
    assert latency_median([1,3])==2


def test_latency_variance():
    assert latency_variance([1,3])==1


def test_latency_budget():
    assert latency_budget([1,3],2)['breached']==1


def test_latency_histogram():
    assert latency_histogram([1,2,3],[1,2])==(1,1,1)


def test_latency_slo():
    assert latency_slo([1,2],threshold=2)['met']


def test_latency_trimmed_mean():
    assert latency_trimmed_mean([1,2,100],trim=.34)==2


def test_latency_delta():
    assert latency_delta([1],[2])['p95']==1


def test_latency_group_reports():
    assert latency_group_reports({'worker':[1]},threshold=2)['worker']['passed']==1


def test_require_latency_slo():
    assert require_latency_slo([1],threshold=2)['met']
