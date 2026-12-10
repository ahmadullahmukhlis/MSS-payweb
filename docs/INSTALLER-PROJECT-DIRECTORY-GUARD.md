# Safe new project target directory preparation

Use for an installer that must never overwrite existing project directories. Parent selection must be trusted. The function creates an empty directory and leaves template generation to the existing installer.

Run `pytest tests/test_installer_project_directory_guard.py`.
