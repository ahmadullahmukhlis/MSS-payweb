# MSS PyWeb Echo

Independent Python distribution for installing the matching core JavaScript broadcast client. This is an asset installer, not the Laravel Echo npm package.

```python
from mss_pyweb_echo import install_echo, verify_client
install_echo("public")
verify_client("public")
```

The destination directory must already exist and be application-owned. Installation refuses overwrites. Verification checks that the generated asset matches the installed core's bundled template (not a signature or publisher attestation). Configure server-side broadcast authorization and the Reverb transport separately. Build with python -m build packages/echo; install with matching core wheel. Not yet published to PyPI.
