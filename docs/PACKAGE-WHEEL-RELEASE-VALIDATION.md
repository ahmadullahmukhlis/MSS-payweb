# Built wheel structural release validation

Run validate_wheel against a trusted locally built distribution before release, listing critical packaged templates and entry-point files. This checks selected structural metadata and archive names without installing or publishing the package. It does not verify RECORD hashes, signatures, dependencies, PyPI ownership or runtime compatibility. Keep existing release checks and installation tests.

Run `pytest tests/test_package_wheel_release_validation.py`.
