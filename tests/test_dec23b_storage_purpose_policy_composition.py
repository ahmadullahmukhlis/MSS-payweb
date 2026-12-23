from pyweb.storage_purpose_disk_registry import *
from pyweb.storage_disk_registry_provider import StorageDisks
class Registry(StorageDisks):
    def __init__(self): self.disks={"a":object(),"b":object()}
    def disk(self,name): return self.disks[name]
def policy(): return PurposeDisks(Registry(),{"uploads":"a","exports":"b"},fallback="a")

def test_require_configured():
    assert policy().require_configured("uploads")=="a"

def test_require_purposes():
    assert policy().require_purposes(["uploads"])=={"uploads":"a"}

def test_only_purposes():
    assert policy().only_purposes(["uploads"]).purposes()==("uploads",)

def test_with_bindings():
    assert policy().with_bindings({"media":"b"}).name("media")=="b"

def test_replace_disk():
    assert policy().replace_disk("a","b").name("uploads")=="b"

def test_authorized_disk():
    assert policy().authorized_disk("uploads",actor="u",authorize=lambda a,p,d:d=="a") is not None

def test_authorized_names():
    assert policy().authorized_names(["uploads"],actor="u",authorize=lambda *a:True)=={"uploads":"a"}

def test_grouped_purposes():
    assert policy().grouped_purposes()=={"a":("uploads",),"b":("exports",)}

def test_policy_changes():
    assert policy().policy_changes(policy().strict())["fallback_changed"]

def test_require_distinct_disks():
    assert policy().require_distinct_disks(["uploads","exports"])=={"uploads":"a","exports":"b"}
