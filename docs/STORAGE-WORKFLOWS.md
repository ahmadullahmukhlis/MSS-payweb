# storage-workflows

Extends existing Storage with text/JSON workflows, streamed checksums, directory operations, metadata and bounded disk-to-disk copying. Trusted root required; directory deletion is deliberately nonrecursive.

- `put_text`
- `get_text`
- `put_json`
- `get_json`
- `checksum`
- `chunks`
- `make_directory`
- `remove_directory`
- `directories`
- `size`
- `last_modified`
- `copy_to`

Run `python -m pytest -q tests/test_storage_workflows.py`. Tests have not been executed in this session.
