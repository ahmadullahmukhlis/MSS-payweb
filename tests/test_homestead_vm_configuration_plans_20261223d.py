import pytest
from pyweb import homestead as m
@pytest.fixture
def vm():return m.VM('ubuntu/jammy','1.0.0')

def test_vm_resources(vm):
    assert m.vm_resources(vm,memory=4096).memory==4096

def test_vm_ports(vm):
    assert m.vm_ports(vm,host=9000).host_port==9000

def test_vm_box(vm):
    assert m.vm_box(vm,'ubuntu/noble','2.0').box_version=='2.0'

def test_vm_origin(vm):
    assert m.vm_origin(vm)=='http://127.0.0.1:8000'

def test_vm_digest(vm):
    assert len(m.vm_digest(vm))==64

def test_vm_changes(vm):
    assert m.vm_changes(vm,m.vm_ports(vm,host=9000))=={'host_port':(8000,9000)}

def test_vm_inventory(vm):
    with pytest.raises(ValueError):m.vm_inventory({'a':vm,'b':vm})

def test_vm_verify_file(vm):
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as root:
        vm.write(root);assert m.vm_verify_file(vm,root).name=='Vagrantfile'

def test_vm_command_plan(vm):
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as root:
        vm.write(root);assert m.vm_command_plan(vm,root,'status')['command']==('vagrant','status')

def test_vm_run_confirmed(vm):
    from tempfile import TemporaryDirectory
    from types import SimpleNamespace
    with TemporaryDirectory() as root:
        vm.write(root);assert m.vm_run_confirmed(vm,root,'status',expected=m.vm_digest(vm),runner=lambda *a,**k:SimpleNamespace(returncode=0))==0
