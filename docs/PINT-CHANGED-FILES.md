# Changed file quality
quality_changed(root, base='HEAD') checks tracked Python files changed relative to a trusted local revision, using NUL-delimited Git output and the existing Ruff runner. Deleted and non-Python files are ignored. New untracked files are deliberately excluded. An empty set is a successful no-op, not a whole-project lint run. Fixing requires an explicit option.
