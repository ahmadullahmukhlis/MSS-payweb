# Release changelog version verification

Run against a trusted Markdown changelog before release. Requires a unique matching level-two version heading and at least one bullet in its section. Does not assess release note accuracy.

Run `pytest tests/test_release_changelog_version_gate.py`.
