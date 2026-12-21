from pyweb.queue_job_dependency_graph import normalized_graph,root_jobs,terminal_jobs,dependencies_of,dependents_of,ancestors_of,descendants_of,ready_jobs,blocked_jobs,dependency_report

def test_normalized_graph():
    g={'a':[],'b':['a'],'c':['a'],'d':['b','c']}
    assert normalized_graph(g)['d']==('b','c')

def test_root_jobs():
    g={'a':[],'b':['a'],'c':['a'],'d':['b','c']}
    assert root_jobs(g)==('a',)

def test_terminal_jobs():
    g={'a':[],'b':['a'],'c':['a'],'d':['b','c']}
    assert terminal_jobs(g)==('d',)

def test_dependencies_of():
    g={'a':[],'b':['a'],'c':['a'],'d':['b','c']}
    assert dependencies_of(g,'d')==('b','c')

def test_dependents_of():
    g={'a':[],'b':['a'],'c':['a'],'d':['b','c']}
    assert dependents_of(g,'a')==('b','c')

def test_ancestors_of():
    g={'a':[],'b':['a'],'c':['a'],'d':['b','c']}
    assert ancestors_of(g,'d')==('a','b','c')

def test_descendants_of():
    g={'a':[],'b':['a'],'c':['a'],'d':['b','c']}
    assert descendants_of(g,'a')==('b','c','d')

def test_ready_jobs():
    g={'a':[],'b':['a'],'c':['a'],'d':['b','c']}
    assert ready_jobs(g,['a'])==('b','c')

def test_blocked_jobs():
    g={'a':[],'b':['a'],'c':['a'],'d':['b','c']}
    assert blocked_jobs(g,['b'])==('d',)

def test_dependency_report():
    g={'a':[],'b':['a'],'c':['a'],'d':['b','c']}
    assert dependency_report(g)['edges']==4
