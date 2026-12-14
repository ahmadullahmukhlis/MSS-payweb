# MSS PyWeb Boost

Build with `python -m build packages/boost` and install alongside the matching core wheel. Install the optional mcp extra to run the SDK-backed server. Configure ProjectContext with explicit package names and local Markdown documents, then create boost_server with explicit route names. Launch via run_stdio only in a trusted developer process. No arbitrary file reading, remote listening, shell execution or environment access is enabled by this companion. Documentation remains untrusted input. Not published to PyPI; full Laravel Boost parity is not claimed.
