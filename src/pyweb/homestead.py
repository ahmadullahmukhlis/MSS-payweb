"""Generate a local-only Vagrant VM configuration without modifying the host."""
from dataclasses import dataclass
from pathlib import Path
import re
import subprocess

@dataclass(frozen=True)
class VM:
    box: str
    box_version: str
    host_port: int = 8000
    guest_port: int = 8000
    memory: int = 2048
    cpus: int = 2

    def __post_init__(self):
        if not isinstance(self.box, str) or not re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+", self.box):
            raise ValueError("Expected trusted Vagrant box name")
        if not isinstance(self.box_version, str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,3}", self.box_version):
            raise ValueError("An exact reviewed box version is required")
        if any(type(v) is not int for v in (self.host_port, self.guest_port, self.memory, self.cpus)) or not (
            1024 <= self.host_port <= 65535 and 1024 <= self.guest_port <= 65535 and
            1024 <= self.memory <= 32768 and 1 <= self.cpus <= 16):
            raise ValueError("Invalid VM resources")

    def render(self):
        return (
            'Vagrant.configure("2") do |config|\n'
            f'  config.vm.box = "{self.box}"\n'
            f'  config.vm.box_version = "{self.box_version}"\n'
            '  config.vm.box_check_update = false\n'
            '  config.ssh.forward_agent = false\n'
            '  config.vm.synced_folder ".", "/vagrant", disabled: true\n'
            f'  config.vm.network "forwarded_port", guest: {self.guest_port}, host: {self.host_port}, host_ip: "127.0.0.1", auto_correct: false\n'
            '  config.vm.provider "virtualbox" do |vb|\n'
            f'    vb.memory = {self.memory}\n'
            f'    vb.cpus = {self.cpus}\n'
            '  end\nend\n'
        )

    def write(self, directory):
        target = Path(directory).resolve() / "Vagrantfile"
        with target.open("x", encoding="utf-8") as stream:
            stream.write(self.render())
        return target

def run(directory, action, *, runner=subprocess.run):
    if action not in ("up", "halt", "status", "ssh", "reload"):
        raise ValueError("Unsupported VM operation")
    root = Path(directory).resolve()
    config = root / "Vagrantfile"
    if not config.is_file() or config.is_symlink():
        raise ValueError("Expected trusted local Vagrantfile")
    return runner(["vagrant", action], cwd=root, shell=False, check=True).returncode

def vm_resources(vm,*,memory=None,cpus=None):
    from dataclasses import replace
    if not isinstance(vm,VM):raise TypeError('VM required')
    return replace(vm,memory=vm.memory if memory is None else memory,cpus=vm.cpus if cpus is None else cpus)

def vm_ports(vm,*,host=None,guest=None):
    from dataclasses import replace
    if not isinstance(vm,VM):raise TypeError('VM required')
    return replace(vm,host_port=vm.host_port if host is None else host,guest_port=vm.guest_port if guest is None else guest)

def vm_box(vm,box,version):
    from dataclasses import replace
    if not isinstance(vm,VM):raise TypeError('VM required')
    return replace(vm,box=box,box_version=version)

def vm_origin(vm):
    if not isinstance(vm,VM):raise TypeError('VM required')
    return f'http://127.0.0.1:{vm.host_port}'

def vm_digest(vm):
    import hashlib
    if not isinstance(vm,VM):raise TypeError('VM required')
    return hashlib.sha256(vm.render().encode()).hexdigest()

def vm_changes(before,after):
    from dataclasses import asdict
    if not isinstance(before,VM) or not isinstance(after,VM):raise TypeError('VM required')
    a,b=asdict(before),asdict(after)
    return {k:(a[k],b[k]) for k in a if a[k]!=b[k]}

def vm_inventory(vms,*,memory_budget=32768,cpu_budget=16):
    from collections.abc import Mapping
    if not isinstance(vms,Mapping) or not 1<=len(vms)<=32 or any(not isinstance(k,str) or not k or not isinstance(v,VM) for k,v in vms.items()):raise ValueError('Invalid VM inventory')
    if len({v.host_port for v in vms.values()})!=len(vms):raise ValueError('Host port collision')
    if type(memory_budget) is not int or type(cpu_budget) is not int or sum(v.memory for v in vms.values())>memory_budget or sum(v.cpus for v in vms.values())>cpu_budget:raise ValueError('Resource budget exceeded')
    return {k:{'origin':vm_origin(v),'memory':v.memory,'cpus':v.cpus,'digest':vm_digest(v)} for k,v in vms.items()}

def vm_verify_file(vm,directory):
    import hmac
    if not isinstance(vm,VM):raise TypeError('VM required')
    path=Path(directory).resolve()/'Vagrantfile'
    if path.is_symlink() or not path.is_file():raise ValueError('Configuration unavailable')
    with path.open('rb') as stream:data=stream.read(65537)
    if len(data)>65536 or not hmac.compare_digest(data,vm.render().encode()):raise ValueError('VM configuration differs')
    return path

def vm_command_plan(vm,directory,action):
    if action not in ('up','halt','status','ssh','reload'):raise ValueError('Unsupported VM operation')
    path=vm_verify_file(vm,directory)
    return {'command':('vagrant',action),'directory':str(path.parent),'digest':vm_digest(vm)}

def vm_run_confirmed(vm,directory,action,*,expected,runner=subprocess.run):
    import hmac
    plan=vm_command_plan(vm,directory,action)
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(plan['digest'],expected):raise ValueError('Configuration not confirmed')
    return run(plan['directory'],action,runner=runner)
