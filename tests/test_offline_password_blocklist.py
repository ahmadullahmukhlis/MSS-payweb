import hashlib
import pytest
from pyweb.password_blocklist import DigestPasswordBlocklist
from pyweb.password_policy_config import password_blocklist_from_env
from pyweb.auth_password_input_policy import PasswordPolicy

def digest(value):return hashlib.sha256(value.encode()).hexdigest()

def test_local_blocklist(tmp_path):
    path=tmp_path/"passwords.sha256"
    path.write_text(digest("blocked-password-123")+"\n"+digest("blocked-password-123").upper()+"\n"+digest("another-password-123")+"\n")
    assert password_blocklist_from_env({}) is None
    blocked=password_blocklist_from_env({"PYWEB_PASSWORD_BLOCKLIST_FILE":str(path)})
    assert blocked.count()==2
    assert blocked("blocked-password-123") and not blocked("different-password-123")
    assert not blocked("Blocked-password-123")
    policy=PasswordPolicy(min_length=12)
    with pytest.raises(ValueError,match="Choose a different"):policy.validate("blocked-password-123",blocklist=blocked)
    assert policy.validate("different-password-123",blocklist=blocked)=="different-password-123"

def test_invalid_blocklists_fail_closed(tmp_path):
    path=tmp_path/"bad"
    for data in (b"",b"plaintext\n",b"f"*65,b"\xff",b"\n"):
        path.write_bytes(data)
        with pytest.raises(ValueError):DigestPasswordBlocklist.from_file(path)
    path.write_text(digest("one")+"\n"+digest("two")+"\n")
    with pytest.raises(ValueError):DigestPasswordBlocklist.from_file(path,max_entries=1)
    with pytest.raises(OSError):password_blocklist_from_env({"PYWEB_PASSWORD_BLOCKLIST_FILE":str(tmp_path/"missing")})
    with pytest.raises(ValueError):DigestPasswordBlocklist.from_file(tmp_path)
