# Route language service

RouteLanguageService provides AST-based literal route completion and duplicate-route diagnostics without importing workspace modules. An editor extension can forward document open/change/close operations and map results to LSP completion and publishDiagnostics. Supports Python files inside a configured root, bounded source and document counts. It is a language-service core, not yet a standalone JSON-RPC server, VS Code extension or full Python type checker. Dynamic routes are intentionally not evaluated.
