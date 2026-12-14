"""Explicit developer context for AI tools; never reads environment or app secrets."""
from importlib.metadata import version, PackageNotFoundError
from pathlib import Path
import re
from .frontend_route_map_export import frontend_routes

class ProjectContext:
    def __init__(self, root, *, packages=(), documents=()):
        self.root = Path(root).resolve()
        self.packages = tuple(packages)
        self.documents = tuple(documents)
        if len(self.packages) > 64 or len(self.documents) > 32:
            raise ValueError("Context inventory too large")
        if any(not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}", name) for name in self.packages):
            raise ValueError("Invalid distribution name")

    def roster(self):
        result = {}
        for name in sorted(set(self.packages)):
            try:
                result[name] = version(name)
            except PackageNotFoundError:
                result[name] = None
        return result

    def docs(self):
        result = {}
        total = 0
        for name in self.documents:
            if not isinstance(name, str) or not re.fullmatch(r"docs/[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*\.md", name):
                raise ValueError("Only explicit Markdown documentation is supported")
            target = self.root / name
            current = self.root
            for part in Path(name).parts:
                current = current / part
                if current.is_symlink():
                    raise ValueError("Documentation symlinks are forbidden")
            if not target.is_file():
                raise ValueError("Documentation file unavailable")
            with target.open("rb") as stream:
                raw = stream.read(32769)
            total += len(raw)
            if len(raw) > 32768 or total > 131072:
                raise ValueError("Documentation budget exceeded")
            result[name] = raw.decode("utf-8")
        return result

    def snapshot(self, app, *, route_names=()):
        return {"packages": self.roster(), "routes": frontend_routes(app, names=route_names),
                "documentation": self.docs()}
