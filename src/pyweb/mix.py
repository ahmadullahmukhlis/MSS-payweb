"""Trusted npm build orchestration and content-addressed static asset manifests.

This is a Python integration with project-owned npm scripts, not a Webpack compiler.
"""
from dataclasses import dataclass
from pathlib import Path
import hashlib
import json
import re
import subprocess

_SEGMENT = re.compile(r"[A-Za-z0-9_.-]{1,150}\Z")
_ALLOWED = frozenset({".js", ".mjs", ".css", ".png", ".jpg", ".jpeg", ".svg", ".webp", ".avif", ".woff", ".woff2", ".ttf", ".ico"})

def _relative(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 512:
        raise ValueError("Invalid relative asset path")
    parts = value.split("/")
    if any(p in ("", ".", "..") or not _SEGMENT.fullmatch(p) for p in parts):
        raise ValueError("Invalid relative asset path")
    return parts

def _child(root, value, *, file=False):
    current = root
    for part in _relative(value):
        current = current / part
        if current.is_symlink():
            raise ValueError("Symbolic links are not allowed")
    if file and not current.is_file():
        raise ValueError("Asset file not found")
    return current

@dataclass(frozen=True)
class AssetBuild:
    root: Path
    project: str = "frontend"
    output: str = "dist"

    def __post_init__(self):
        root = Path(self.root).resolve(strict=True)
        if not root.is_dir():
            raise ValueError("Project root must be a directory")
        _relative(self.project)
        _relative(self.output)
        object.__setattr__(self, "root", root)

    @property
    def workspace(self):
        workspace = _child(self.root, self.project)
        if not workspace.is_dir():
            raise ValueError("Frontend workspace not found")
        return workspace

    def run(self, *, mode="build", runner=subprocess.run, timeout=300):
        """Execute one fixed npm script from a trusted workspace, without a shell."""
        if mode not in ("build", "watch", "dev"):
            raise ValueError("Unsupported asset script")
        if type(timeout) is not int or not 1 <= timeout <= 3600:
            raise ValueError("Invalid execution timeout")
        if not callable(runner):
            raise TypeError("Expected build runner")
        workspace = self.workspace
        package = _child(workspace, "package.json", file=True)
        if package.stat().st_size > 1_000_000:
            raise ValueError("Package manifest too large")
        from .http_json_body_strict import decode_strict_json
        with package.open("rb") as stream:
            config = decode_strict_json(stream.read(1000001),max_bytes=1000000)
        scripts = config.get("scripts") if isinstance(config, dict) else None
        if not isinstance(scripts, dict) or not isinstance(scripts.get(mode), str) or not scripts[mode].strip():
            raise ValueError("Requested npm script is not configured")
        result=runner(["npm", "run", mode], cwd=workspace, check=True, timeout=timeout)
        if result.returncode!=0:
            raise subprocess.CalledProcessError(result.returncode,["npm","run",mode])
        return result

    def manifest(self, assets, *, max_bytes=64 * 1024 * 1024):
        """Hash explicitly selected output files; never enumerate or expose secrets."""
        if not isinstance(assets, (list, tuple)) or not 1 <= len(assets) <= 256:
            raise ValueError("Invalid asset selection")
        if type(max_bytes) is not int or not 1 <= max_bytes <= 256 * 1024 * 1024:
            raise ValueError("Invalid size budget")
        output = _child(self.workspace, self.output)
        if not output.is_dir():
            raise ValueError("Build output directory not found")
        for asset in assets:
            _relative(asset)
        if len(set(assets))!=len(assets):
            raise ValueError("Duplicate asset")
        result = {}
        total = 0
        for asset in assets:
            parts = _relative(asset)
            if any(part.startswith(".") for part in parts):
                raise ValueError("Hidden assets are not allowed")
            if asset in result or Path(asset).suffix.lower() not in _ALLOWED:
                raise ValueError("Duplicate or unsupported asset")
            path = _child(output, asset, file=True)
            if path.stat().st_size>max_bytes-total:
                raise ValueError("Asset size budget exceeded")
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                while True:
                    chunk = stream.read(65536)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_bytes:
                        raise ValueError("Asset size budget exceeded")
                    digest.update(chunk)
            result[asset] = "/" + asset + "?id=" + digest.hexdigest()
        return result

def versioned_asset(manifest, asset):
    """Resolve a versioned URL from a trusted generated manifest."""
    parts = _relative(asset)
    if any(part.startswith(".") for part in parts):
        raise ValueError("Hidden assets are not allowed")
    if not isinstance(manifest, dict) or asset not in manifest:
        raise KeyError("Unknown asset")
    value = manifest[asset]
    if not isinstance(value, str) or not re.fullmatch(re.escape("/" + asset + "?id=") + r"[0-9a-f]{64}", value):
        raise ValueError("Invalid asset manifest entry")
    return value
