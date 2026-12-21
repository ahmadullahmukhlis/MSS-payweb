from pyweb.queue_job_dependency_graph import execution_states, execution_counts, dispatch_candidates, critical_path, job_depths, job_subgraph, job_graph_changes, append_job, remove_terminal_job, graph_completion_report

def test_execution_states():
    g={'a':[],'b':['a']}
    assert execution_states(g)=={'a':'ready','b':'waiting'}


def test_execution_counts():
    g={'a':[],'b':['a']}
    assert execution_counts(g)=={'ready':1,'waiting':1}


def test_dispatch_candidates():
    g={'a':[],'b':['a']}
    assert dispatch_candidates(g,capacity=1)==('a',)


def test_critical_path():
    g={'a':[],'b':['a']}
    assert critical_path(g,{'a':2,'b':3})=={'duration':5,'jobs':('a','b')}


def test_job_depths():
    g={'a':[],'b':['a']}
    assert job_depths(g)=={'a':0,'b':1}


def test_job_subgraph():
    g={'a':[],'b':['a']}
    assert job_subgraph(g,['b'])=={'a':(),'b':('a',)}


def test_job_graph_changes():
    g={'a':[],'b':['a']}
    assert job_graph_changes(g,{'a':[]})['removed']==('b',)


def test_append_job():
    g={'a':[],'b':['a']}
    assert append_job(g,'c',['b'])['c']==('b',)


def test_remove_terminal_job():
    g={'a':[],'b':['a']}
    assert remove_terminal_job(g,'b')=={'a':()}


def test_graph_completion_report():
    g={'a':[],'b':['a']}
    assert graph_completion_report(g,completed=['a','b'])['successful']
