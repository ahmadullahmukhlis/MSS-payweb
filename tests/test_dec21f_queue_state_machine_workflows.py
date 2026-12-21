from pyweb.queue_job_state_transitions import states,terminal_states,predecessors,transition_path,valid_history,reachable_states,shortest_path,require_terminal,transition_counts,transition_report

def test_states():
    assert states()==('pending','running','failed','succeeded','cancelled')

def test_terminal_states():
    assert terminal_states()==('succeeded','cancelled')

def test_predecessors():
    assert predecessors('running')==('pending',)

def test_transition_path():
    assert transition_path('pending',['running','succeeded'])=='succeeded'

def test_valid_history():
    assert not valid_history(['pending','succeeded'])

def test_reachable_states():
    assert reachable_states('failed')==('pending','running','succeeded','cancelled')

def test_shortest_path():
    assert shortest_path('pending','succeeded')==('pending','running','succeeded')

def test_require_terminal():
    assert require_terminal('succeeded')=='succeeded'

def test_transition_counts():
    assert transition_counts(['pending','running','failed'])=={('pending','running'):1,('running','failed'):1}

def test_transition_report():
    assert transition_report(['pending','cancelled'])['terminal']
