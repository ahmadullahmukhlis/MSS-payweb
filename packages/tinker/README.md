# MSS PyWeb Tinker

An independent local Python REPL for trusted application development, inspired by Laravel Tinker. Run `pyweb-tinker --project .` from an installed application. The namespace provides app, db, Model, project and (when available) migrator. This executes trusted project code with your OS privileges. Never expose it as a network service. No automatic commits or migrations are performed by the console itself. Build with `python -m build packages/tinker` and install alongside the matching core wheel. Not yet published to PyPI.
