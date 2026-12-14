# Language server

Configure an editor LSP client to launch python -m pyweb.lsp_server --root /trusted/workspace. The server supports initialization, full text open/change/close, route completion, diagnostics, shutdown and exit over stdio. It never imports workspace code or opens a network listener. Document updates are limited to the configured workspace. Completions include indexed literal routes rather than context-sensitive Python types. A VS Code extension and richer symbol analysis remain separate work.
