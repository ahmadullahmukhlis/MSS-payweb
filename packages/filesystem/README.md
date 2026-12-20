# MSS PyWeb Filesystem

Independent named-disk companion inspired by Illuminate Filesystem. Exposes the matching core's local storage and disk registry. Adds bounded, checksum-verified snapshot reads.

```python
from mss_pyweb_filesystem import Disks, read_verified
disks = Disks()
disks.local("local", "storage/private")
data = read_verified(disks.disk(), "document.txt", sha256=expected_digest)
```

Supply the expected digest from a trusted source. Storage roots must be application-owned. S3 registration is available through the core's optional S3 dependencies; the verified reader requires a disk supporting get_bounded. This does not imply Flysystem driver parity. Build with python -m build packages/filesystem and install with matching core wheel. Not yet published to PyPI.
