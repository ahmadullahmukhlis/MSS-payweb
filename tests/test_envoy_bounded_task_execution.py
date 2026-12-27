import itertools
import subprocess
from types import SimpleNamespace

import pytest

from pyweb.envoy import Deployment, Host, Task


def deployment():
    return Deployment({"web": Host("example.com", "deploy")}, [Task("build", ("true",))])


def test_unbounded_task_iterator_is_rejected_without_running():
    calls = []
    def tasks():
        for index in itertools.count():
            if index > 100:
                pytest.fail("Consumed beyond task admission limit")
            yield "build"
    with pytest.raises(ValueError):
        deployment().run("web", tasks(), runner=lambda *a, **kw: calls.append(a))
    assert not calls


def test_text_is_not_a_task_sequence():
    with pytest.raises(ValueError):
        deployment().run("web", "build", dry_run=True)


def test_valid_generator_remains_supported():
    assert len(deployment().run("web", iter(["build"]), dry_run=True)) == 1


@pytest.mark.parametrize("confirmed", [False, True])
def test_nonzero_runner_stops_execution(confirmed):
    service = deployment()
    calls = []
    def runner(command, **kwargs):
        calls.append(command)
        return SimpleNamespace(returncode=7)
    with pytest.raises(subprocess.CalledProcessError) as error:
        if confirmed:
            digest = service.plan_digest(["web"], ["build", "build"])
            service.run_confirmed(["web"], ["build", "build"], expected=digest, runner=runner)
        else:
            service.run("web", ["build", "build"], runner=runner)
    assert error.value.returncode == 7
    assert len(calls) == 1
