from pyweb.ai_provider_request_observability import ProviderMetrics
def _gate(fn):
    m=ProviderMetrics()
    for op in ('embed','complete'):m.record({'operation':op,'outcome':'completed','seconds':1})
    return fn(m,maximum_seconds=1)

from pyweb.ai_provider_request_observability import observation_inventory, observation_outcomes, observation_latency_budget, observation_slo, observation_slo_operations, observation_slo_gate, observation_merge, observation_histogram, observation_average, observation_public_report

def test_observation_inventory():
    rows=[{'operation':'embed','outcome':'completed','seconds':1},{'operation':'complete','outcome':'failed','seconds':2}]
    assert observation_inventory(rows)==tuple(rows)


def test_observation_outcomes():
    rows=[{'operation':'embed','outcome':'completed','seconds':1},{'operation':'complete','outcome':'failed','seconds':2}]
    assert observation_outcomes(rows)=={'completed':1,'failed':1}


def test_observation_latency_budget():
    rows=[{'operation':'embed','outcome':'completed','seconds':1},{'operation':'complete','outcome':'failed','seconds':2}]
    assert observation_latency_budget(rows,1)['within']==1


def test_observation_slo():
    rows=[{'operation':'embed','outcome':'completed','seconds':1},{'operation':'complete','outcome':'failed','seconds':2}]
    assert observation_slo(rows,maximum_seconds=1,target=.5)['met']


def test_observation_slo_operations():
    rows=[{'operation':'embed','outcome':'completed','seconds':1},{'operation':'complete','outcome':'failed','seconds':2}]
    assert observation_slo_operations(rows,maximum_seconds=1)['embed']['met']


def test_observation_slo_gate():
    rows=[{'operation':'embed','outcome':'completed','seconds':1},{'operation':'complete','outcome':'failed','seconds':2}]
    assert _gate(observation_slo_gate)['embed']['met']


def test_observation_merge():
    rows=[{'operation':'embed','outcome':'completed','seconds':1},{'operation':'complete','outcome':'failed','seconds':2}]
    assert observation_merge({'rows':rows,'dropped':0})['rows']==tuple(rows)


def test_observation_histogram():
    rows=[{'operation':'embed','outcome':'completed','seconds':1},{'operation':'complete','outcome':'failed','seconds':2}]
    assert observation_histogram(rows,[1])==(1,1)


def test_observation_average():
    rows=[{'operation':'embed','outcome':'completed','seconds':1},{'operation':'complete','outcome':'failed','seconds':2}]
    assert observation_average(rows)==1.5


def test_observation_public_report():
    rows=[{'operation':'embed','outcome':'completed','seconds':1},{'operation':'complete','outcome':'failed','seconds':2}]
    assert observation_public_report(rows)['count']==2
