# MSS PyWeb MCP

Local MCP tools, resources, prompts and stdio server.

Build with `python -m build packages/mcp` and install the resulting wheel alongside the matching core wheel. Import `Tool`, `Resource`, `Prompt`, `create_server`, `run_stdio` from `mss_pyweb_mcp`.

Register explicit Tool, Resource and Prompt objects with create_server and launch run_stdio from a trusted local process. Remote transport, authorization for remote callers and full protocol coverage are not provided.

This is an independent alpha implementation, not a claim of full Laravel parity or a published PyPI package. CI and live integration verification are required.
