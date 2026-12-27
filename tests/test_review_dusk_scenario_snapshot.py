from pyweb.dusk_sessions import run_scenarios

def test_scenario_snapshot():
    scenarios={}
    def first(browser):
        scenarios["second"]=lambda b:False
        return True
    scenarios.update(first=first,second=lambda b:True)
    assert run_scenarios(None,scenarios)=={"first":True,"second":True}
