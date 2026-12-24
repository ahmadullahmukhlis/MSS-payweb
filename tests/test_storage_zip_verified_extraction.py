from hashlib import sha256
from zipfile import ZipFile
import pytest
from pyweb.storage_zip_extract import zip_extract_verified

def fixture(tmp_path):
    source=tmp_path/"input.zip"
    rows={"folder/a.txt":b"first","b.txt":b"second"}
    with ZipFile(source,"w") as z:
        for name,data in rows.items():z.writestr(name,data)
    expected={name:{"bytes":len(data),"sha256":sha256(data).hexdigest()} for name,data in rows.items()}
    return source,expected

def extract(source,root,expected,**options):
    return zip_extract_verified(source,root,"restored",expected,**{
        "actor":"operator","authorize":lambda *a:True,"authorize_member":lambda *a:True,**options})

def test_verified_extract_exact_bytes(tmp_path):
    source,expected=fixture(tmp_path)
    dest=extract(source,tmp_path,expected)
    assert (dest/"folder/a.txt").read_bytes()==b"first"
    assert (dest/"b.txt").read_bytes()==b"second"
    with pytest.raises(FileExistsError):extract(source,tmp_path,expected)

def test_manifest_mismatch_rolls_back(tmp_path):
    source,expected=fixture(tmp_path)
    expected["b.txt"]["sha256"]="0"*64
    with pytest.raises(ValueError,match="integrity"):extract(source,tmp_path,expected)
    assert not (tmp_path/"restored").exists()

def test_member_authorization_precedes_writes(tmp_path):
    source,expected=fixture(tmp_path)
    calls=[]
    def policy(actor,destination,member,directory):
        calls.append(member)
        assert not (tmp_path/"restored").exists()
        return member!="b.txt"
    with pytest.raises(PermissionError):extract(source,tmp_path,expected,authorize_member=policy)
    assert calls==["folder/a.txt","b.txt"]
    assert not (tmp_path/"restored").exists()

def test_inventory_and_budget_preflight(tmp_path):
    source,expected=fixture(tmp_path)
    with pytest.raises(ValueError):extract(source,tmp_path,{"b.txt":expected["b.txt"]})
    with pytest.raises(ValueError):extract(source,tmp_path,expected,max_entries=1)
    assert not (tmp_path/"restored").exists()
