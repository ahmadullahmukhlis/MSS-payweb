# Local development workspaces

Register trusted local projects with Project(name, root, port) and Workspaces. Save a private non-overwriting JSON inventory, load it later and run a selected project in the foreground using the current Python interpreter and Uvicorn reload. Activate the intended project virtual environment first. The listener binds only to loopback; use Ctrl-C to stop. Never load registries from untrusted sources, because starting a project imports its Python code. No desktop GUI, system daemon, automatic DNS or runtime installer is included.
