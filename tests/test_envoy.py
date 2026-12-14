import subprocess
import shlex
import pytest
from pyweb.envoy import Host, Task, Deployment

def test_dry_run_and_quoted_remote_arguments():
    task = Task('release', ('printf', '%s', 'a; echo unexpected'))
    deployment = Deployment({'prod': Host('example.org', 'deploy')}, [task])
    argv = deployment.run('prod', ['release'], dry_run=True)[0]
    assert 'StrictHostKeyChecking=yes' in argv
    assert 'ForwardAgent=no' in argv
    assert shlex.split(argv[-1]) == list(task.argv)
    assert argv[-2] == 'deploy@example.org'

def test_stop_after_error_and_validate_all_tasks_first():
    calls = []
    def runner(argv, **kwargs):
        calls.append(argv)
        assert kwargs['shell'] is False and kwargs['check'] is True
        raise subprocess.CalledProcessError(1, argv)
    deploy = Deployment({'prod': Host('example.org', 'deploy')}, [Task('first', ('true',)), Task('second', ('false',))])
    with pytest.raises(KeyError):
        deploy.run('prod', ['first', 'absent'], runner=runner)
    assert calls == []
    with pytest.raises(subprocess.CalledProcessError):
        deploy.run('prod', ['first', 'second'], runner=runner)
    assert len(calls) == 1
    with pytest.raises(ValueError):
        Host('-oProxyCommand=x', 'root')
