from pyweb.homestead import VM,vm_review,run_reviewed
import pytest

def test_review(tmp_path):
    vm=VM('vendor/box','1.0')
    assert vm_review(vm,tmp_path)['state']=='missing'
    path=vm.write(tmp_path)
    assert vm_review(vm,tmp_path)['state']=='matching'
    path.write_text('changed')
    assert vm_review(vm,tmp_path)['state']=='changed'
    with pytest.raises(ValueError):run_reviewed(vm,tmp_path,'status')
