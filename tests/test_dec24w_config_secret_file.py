import os
import pytest
from pyweb import config_secret_file as secret

def write(root,name,data):
    p=root/name;p.write_bytes(data);p.chmod(0o600)
    return p

def test_total_budget_includes_line_endings(tmp_path):
    write(tmp_path,"a",b"a\n");write(tmp_path,"b",b"b\n")
    assert secret.secret_file_inventory(tmp_path,["a","b"],max_total=4)=={"a":"a","b":"b"}
    with pytest.raises((ValueError,PermissionError)):
        secret.secret_file_inventory(tmp_path,["a","b"],max_total=3)

def test_invalid_later_name_precedes_open(tmp_path,monkeypatch):
    calls=[]
    original=os.open
    def tracked(*args,**kwargs):
        calls.append(args)
        return original(*args,**kwargs)
    monkeypatch.setattr(os,"open",tracked)
    with pytest.raises(ValueError):secret.secret_file_inventory(tmp_path,["a","../b"])
    assert calls==[]

def test_directory_identity_remains_pinned(tmp_path,monkeypatch):
    root=tmp_path/"root";root.mkdir()
    write(root,"a",b"a");write(root,"b",b"original")
    replacement=tmp_path/"replacement";replacement.mkdir()
    write(replacement,"b",b"replacement")
    original=os.open
    def swap(path,*args,**kwargs):
        fd=original(path,*args,**kwargs)
        if path=="a":
            root.rename(tmp_path/"old")
            replacement.rename(root)
        return fd
    monkeypatch.setattr(os,"open",swap)
    assert secret.secret_file_inventory(root,["a","b"])=={"a":"a","b":"original"}

def test_private_and_no_symlink(tmp_path):
    p=write(tmp_path,"a",b"a")
    p.chmod(0o644)
    with pytest.raises(PermissionError):secret.secret_file_inventory(tmp_path,["a"])
    p.chmod(0o600)
    (tmp_path/"link").symlink_to(p)
    with pytest.raises(OSError):secret.secret_file_inventory(tmp_path,["a","link"])
