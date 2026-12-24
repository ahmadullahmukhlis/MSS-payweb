from types import SimpleNamespace
from pyweb.envoy import Deployment,Host,Task
from pyweb.envoy_group_orchestration import GroupDeployment,Stage

def setup():
    d=Deployment({"one":Host("one.example.org","deploy"),"two":Host("two.example.org","deploy")},
        [Task("install",("install-app",)),Task("undo",("rollback-app",))])
    g=GroupDeployment(d,{"web":["one","two"]})
    stages=[Stage("install","undo")]
    expected=g.digest(g.plan("web",stages,actor=1,authorize=lambda *a:True))
    return d,g,stages,expected

def test_revoked_forward_permission_compensates_prior_step():
    d,g,stages,expected=setup()
    calls=[]
    def authorize(actor,host,task):
        return not calls or host!="two" or task!="install"
    def run(argv,**kwargs):
        calls.append(argv[-1])
        return SimpleNamespace(returncode=0)
    report=g.execute("web",stages,actor=1,authorize=authorize,expected=expected,runner=run)
    assert report.failure==("two","install","denied")
    assert report.compensated==(("one","undo"),)
    assert calls==["install-app","rollback-app"]

def test_changed_configuration_not_executed():
    d,g,stages,expected=setup()
    calls=[]
    def run(argv,**kwargs):
        calls.append(argv[-1])
        d.tasks["install"]=Task("install",("different-app",))
        return SimpleNamespace(returncode=0)
    report=g.execute("web",stages,actor=1,authorize=lambda *a:True,expected=expected,runner=run)
    assert report.failure==("two","install","configuration-changed")
    assert calls==["install-app","rollback-app"]

def test_revoked_rollback_policy_prevents_next_forward_step():
    d,g,stages,expected=setup()
    calls=[]
    def authorize(actor,host,task):
        return not calls or host!="two" or task!="undo"
    def run(argv,**kwargs):
        calls.append(argv[-1])
        return SimpleNamespace(returncode=0)
    report=g.execute("web",stages,actor=1,authorize=authorize,expected=expected,runner=run)
    assert report.failure==("two","install","rollback-denied")
    assert calls==["install-app","rollback-app"]
