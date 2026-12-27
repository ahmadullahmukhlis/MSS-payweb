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
        if not isinstance(self.box, str) or len(self.box)>160 or not re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+", self.box):
            raise ValueError("Expected trusted Vagrant box name")
        if not isinstance(self.box_version, str) or len(self.box_version)>64 or not re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,3}", self.box_version):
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
        root = Path(directory).resolve(strict=True)
        if not root.is_dir():raise NotADirectoryError(root)
        target = root / "Vagrantfile"
        with target.open("x", encoding="utf-8") as stream:
            stream.write(self.render())
        return target

def run(directory, action, *, runner=subprocess.run, timeout=None):
    if timeout is not None and (type(timeout) is not int or not 1<=timeout<=86400):
        raise ValueError("Invalid VM operation timeout")
    if action not in ("up", "halt", "status", "ssh", "reload"):
        raise ValueError("Unsupported VM operation")
    root = Path(directory).resolve()
    config = root / "Vagrantfile"
    if not config.is_file() or config.is_symlink():
        raise ValueError("Expected trusted local Vagrantfile")
    options={} if timeout is None else {"timeout":timeout}
    result=runner(["vagrant", action], cwd=root, shell=False, check=True, **options)
    if result.returncode!=0:
        raise subprocess.CalledProcessError(result.returncode,["vagrant",action])
    return result.returncode


def vm_review(vm,directory):
    import hashlib
    if not isinstance(vm,VM):raise TypeError("Expected VM")
    root=Path(directory).resolve(strict=True)
    if not root.is_dir():raise NotADirectoryError(root)
    path=root/"Vagrantfile"
    expected=vm.render().encode("utf-8")
    digest=hashlib.sha256(expected).hexdigest()
    if path.is_symlink():raise ValueError("Symlinked configuration")
    if not path.exists():return {"state":"missing","expected_sha256":digest,"actual_sha256":None}
    if not path.is_file():raise ValueError("Invalid configuration")
    with path.open("rb") as stream:actual=stream.read(1048577)
    if len(actual)>1048576:raise ValueError("Configuration exceeds review budget")
    return {"state":"matching" if actual==expected else "changed","expected_sha256":digest,"actual_sha256":hashlib.sha256(actual).hexdigest()}

def run_reviewed(vm,directory,action,**options):
    if vm_review(vm,directory)["state"]!="matching":raise ValueError("VM configuration differs from review")
    return run(directory,action,**options)
