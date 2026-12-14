# Add reviewed Ruff presets for Pint-inspired project quality configuration

Use install_preset(project_root, 'standard') or 'strict' to create an explicit Ruff configuration for existing pyweb format/lint commands. The installer refuses to shadow an existing Ruff configuration and validates Python target and line length. No automatic formatting or fixes are applied. Review any selected stricter rules with your project before enabling CI enforcement.
