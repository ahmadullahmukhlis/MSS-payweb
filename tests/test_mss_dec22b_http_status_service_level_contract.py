from pyweb import http_status_classification as m
rows=[200,201,429,503]

def test_status_code_counts():
    assert m.status_code_counts(rows)=={200:1,201:1,429:1,503:1}

def test_status_slo_policy():
    assert m.status_slo_policy()['minimum_samples']==1

def test_status_slo_report():
    assert m.status_slo_report(rows,m.status_slo_policy())['issues']==('success','server_error')

def test_status_slo_require():
    assert m.status_slo_require([200],m.status_slo_policy())['ready']

def test_status_slo_fleet():
    assert m.status_slo_fleet({'a':[200]},{'a':m.status_slo_policy()})['a']['ready']

def test_status_slo_failed_services():
    assert m.status_slo_failed_services({'a':rows},{'a':m.status_slo_policy()})==('a',)

def test_status_retry_indices():
    assert m.status_retry_indices(rows,'GET')==(2,3)

def test_status_require_class():
    assert m.status_require_class(200,'success')==200

def test_status_contract_batch():
    assert m.status_contract_batch([])==()

def test_status_histogram_delta():
    assert m.status_histogram_delta([200],[503])=={200:-1,503:1}
