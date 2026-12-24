import subprocess
from types import SimpleNamespace
import pytest
from pyweb.envoy import Deployment, Host, Task
from pyweb.envoy_group_orchestration import GroupDeployment, Stage


def setup():
    deployment=Deployment({"one":Host("one.example.org","deploy"),
                           "two":Host("two.example.org","deploy")},
                          [Task("install",("install-app",)),Task("restart",("restart-app",)),
                           Task("undo",("rollback-app",))])
    return GroupDeployment(deployment,{"web":["one","two"]})


def allow(*args):
    return True


def stages():
    return [Stage("install","undo"),Stage("restart")]


def test_stage_order_and_condition():
    service=setup()
    plan=service.plan("web",stages(),actor="operator",authorize=allow)
    assert [(r.host,r.task) for r in plan]==[("one","install"),("two","install"),
                                           ("one","restart"),("two","restart")]
    filtered=service.plan("web",stages(),actor="operator",authorize=allow,
                           enabled=lambda h,t:h=="one")
    assert [(r.host,r.task) for r in filtered]==[("one","install"),("one","restart")]
    assert service.digest(plan)!=service.digest(filtered)


def test_failure_and_reverse_compensation():
    service=setup()
    plan=service.plan("web",stages(),actor="operator",authorize=allow)
    calls=[]
    def runner(argv,**options):
        calls.append((argv[-2],argv[-1]))
        assert options["shell"] is False and options["check"] is True
        assert "StrictHostKeyChecking=yes" in argv
        if argv[-1]=="restart-app":
            raise subprocess.CalledProcessError(1,argv,stderr=b"private")
        return SimpleNamespace(returncode=0)
    report=service.execute("web",stages(),actor="operator",authorize=allow,
                           expected=service.digest(plan),runner=runner)
    assert not report.success
    assert report.failure==("one","restart","nonzero")
    assert report.compensated==(("two","undo"),("one","undo"))
    assert "private" not in repr(report)
    assert calls[-2:]==[("deploy@two.example.org","rollback-app"),
                       ("deploy@one.example.org","rollback-app")]


def test_plan_changes_or_denial_before_execution():
    service=setup()
    def never(*a,**kw):
        pytest.fail("runner must not execute")
    plan=service.plan("web",stages(),actor="operator",authorize=allow)
    with pytest.raises(ValueError,match="changed"):
        service.execute("web",stages(),actor="operator",authorize=allow,
                        expected=service.digest(plan),enabled=lambda h,t:h=="one",runner=never)
    with pytest.raises(PermissionError):
        service.execute("web",stages(),actor="operator",authorize=lambda a,h,t:t!="undo",
                        expected=service.digest(plan),runner=never)


def test_compensation_failure():
    service=setup()
    plan=service.plan("web",stages(),actor="operator",authorize=allow)
    def runner(argv,**kw):
        if argv[-1] in ("restart-app","rollback-app"):
            raise subprocess.TimeoutExpired(argv,1)
        return SimpleNamespace(returncode=0)
    report=service.execute("web",stages(),actor="operator",authorize=allow,
                           expected=service.digest(plan),runner=runner)
    assert report.failure==("one","restart","timeout")
    assert report.compensation_failures==(("two","undo","timeout"),("one","undo","timeout"))
