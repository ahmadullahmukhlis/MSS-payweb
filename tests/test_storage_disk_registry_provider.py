from pyweb.core import Application
from pyweb.filesystem import Storage
from pyweb.storage_disk_registry_provider import StorageProvider,StorageDisks
def test_disks(tmp_path):
    app=Application(providers=[StorageProvider({"local":Storage(tmp_path/"a"),"archive":Storage(tmp_path/"b")})])
    disks=app.container.resolve(StorageDisks)
    disks.disk().put("item",b"a")
    assert not disks.disk("archive").exists("item")
