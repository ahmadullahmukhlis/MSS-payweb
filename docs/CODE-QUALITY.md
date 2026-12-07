# Python code quality (Pint-inspired)

Install the optional quality extra in the Python environment that runs PyWeb. For this source checkout use python -m pip install -e '.[quality]'; for a published release supporting this feature use python -m pip install 'mss-pyweb[quality]'. Generated applications include Ruff in the development dependency group and a pyproject.toml configuration targeting Python 3.11 with line length 100 and exclusions for runtime storage, cache, frontend and integrations.

Commands, run from a directory containing pyproject.toml:

    pyweb format                 # format Python source in the project
    pyweb format --check         # report formatting changes without editing
    pyweb lint                   # lint without edits
    pyweb lint --fix             # apply Ruff's configured safe fixes
    pyweb quality:check          # run lint and formatting checks
    pyweb quality:check app/models

Commands propagate the Ruff exit status. Combined checking runs both checks even if lint fails. Explicit paths must exist and resolve inside the project. Ruff exclusions remain effective for explicitly selected paths. The wrapper uses the same Python interpreter, fixed argument vectors and no shell. It does not automatically install packages. Project configuration is trusted; this is not a sandbox for arbitrary directories or symlinked descendants. Review every edit, particularly imports used for registration side effects. Ruff's fix safety classification is not a proof of behavioral equivalence. Formatting and lint checks disable automatic lint fixing; the linter's unsafe-fixes option is explicitly disabled. No frontend formatter, PHP formatter, type checker, or changed-files-only mode is included. The existing framework source is not reformatted automatically.

Testing: six local focused checks passed in a mirrored source tree, covering command construction, no-fix flags, path validation, missing dependency handling, CLI status and scaffold configuration. Ruff was not installed locally, so the real-engine mutation/check test was skipped. The new CI workflow installs Ruff explicitly and verifies its executable before running all seven tests. Verify CI before marking the module complete.

Reference: https://docs.astral.sh/ruff/configuration/
