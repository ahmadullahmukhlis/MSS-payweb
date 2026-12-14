import pytest
from pyweb.homestead import VM, run

def test_config_is_local_and_non_overwriting(tmp_path):
    vm = VM('example/ubuntu', '1.2.3')
    target = vm.write(tmp_path)
    assert 'host_ip: "127.0.0.1"' in target.read_text()
    assert 'disabled: true' in target.read_text()
    assert 'box_version = "1.2.3"' in target.read_text()
    with pytest.raises(FileExistsError):
        vm.write(tmp_path)
    with pytest.raises(ValueError):
        VM('example/ubuntu', 'latest')

def test_trusted_vm_operations(tmp_path):
    VM('example/ubuntu', '1.2.3').write(tmp_path)
    seen = []
    class Result:
        returncode = 0
    def runner(argv, **kwargs):
        seen.append((argv, kwargs))
        return Result()
    assert run(tmp_path, 'status', runner=runner) == 0
    assert seen[0][0] == ['vagrant','status']
    assert seen[0][1]['shell'] is False
    with pytest.raises(ValueError):
        run(tmp_path, 'destroy', runner=runner)
