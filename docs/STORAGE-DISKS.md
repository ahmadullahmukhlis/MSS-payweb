# Named storage disks

Generated applications register a private local disk and, if PYWEB_S3_BUCKET is set, a lazy S3 disk. Optional environment variables: PYWEB_S3_ENDPOINT and PYWEB_S3_PREFIX. Credentials are obtained from the normal boto3 credential chain; install the s3 extra for S3. Existing applications can register the same container instance manually.

```python
from pyweb.disks import Disks
disks = app.container.resolve(Disks)
disks.disk().put('report.txt', b'content')
disks.disk('s3').put('report.txt', b'content')
```

Use trusted application configuration and register disks at startup. A disk name is not an authorization boundary; do not let a request select arbitrary disk names or paths without policy checks. Each named disk is constructed lazily once per process. Only put/get/delete are required for custom disks; advanced capabilities differ by backend. Local storage is private and must not be exposed through static serving. S3 configuration is environment-based and is not part of the JSON cache.
