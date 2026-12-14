# MSS PyWeb Prompts

Validated interactive console prompts and project wizard.

Build with `python -m build packages/prompts` and install the resulting wheel alongside the matching core wheel. Import `Prompts`, `PromptCancelled`, `PromptUnavailable`, `project_wizard`, `SearchPrompts` from `mss_pyweb_prompts`.

Use Prompts in trusted application commands and SearchPrompts for searchable choices and sequential progress. Noninteractive input requires explicit defaults. Password entry uses a trusted terminal reader; never log the returned secret.

This is an independent alpha implementation, not a claim of full Laravel parity or a published PyPI package. CI and live integration verification are required.
