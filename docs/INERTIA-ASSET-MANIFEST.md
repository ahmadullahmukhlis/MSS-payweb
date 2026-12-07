# Inertia build manifest resolution

Construct the existing Inertia adapter from a trusted Vite manifest with from_manifest(path, entry). Manifest content determines asset version, enabling existing version mismatch handling. Configure the reverse proxy to serve the corresponding asset prefix.

Run `pytest tests/test_inertia_asset_manifest.py`.
