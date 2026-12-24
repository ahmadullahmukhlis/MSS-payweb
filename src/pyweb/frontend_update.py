"""Refresh framework-owned browser assets without replacing application files."""
import base64
import json
from .shared_ui import angular_public_assets
from pathlib import Path
from tempfile import mkdtemp
from shutil import copy2
from .template_loader import template_files


def update_frontend(root, *, apply=False):
    root = Path(root).resolve(strict=True)
    target = root / "frontend"
    public = target / "public"
    if target.is_symlink() or public.is_symlink() or not (target / "package.json").is_file() or (public.exists() and not public.is_dir()):
        raise ValueError("Expected an existing generated npm frontend")
    angular_path = target / "angular.json"
    index_path = target / "src/index.html"
    if angular_path.is_symlink() or index_path.is_symlink():
        raise ValueError("Refusing symlinked Angular files")
    angular_config = None
    if angular_path.is_file() and index_path.is_file():
        if "/mss-workspace.js" in index_path.read_text(encoding="utf-8"):
            data = json.loads(angular_path.read_text(encoding="utf-8"))
            if angular_public_assets(data):
                angular_config = (json.dumps(data, indent=2) + "\n").encode("utf-8")
    if not (public / "mss-workspace.js").is_file() and not (
        angular_path.is_file() and index_path.is_file()
        and "/mss-workspace.js" in index_path.read_text(encoding="utf-8")
    ):
        raise ValueError("Legacy frontend: regenerate it once with the current starter")
    files = template_files("frontends", "shared-ui")
    logo = base64.b64decode(files.pop("mss-reference-logo.b64"), validate=False)
    # Configuration belongs to the application, including custom resources.
    default_config = files.pop("mss-config.js")
    config_path = public / "mss-config.js"
    if config_path.is_symlink():
        raise ValueError("Refusing symlinked frontend configuration")
    if not config_path.exists():
        files["mss-config.js"] = default_config
    else:
        config = config_path.read_text(encoding="utf-8")
        old = "register: 'register', dashboard: 'dashboard'"
        new = "register: 'register', forgot: 'forgot', reset: 'reset', verify: 'verify', recovery: 'recovery', dashboard: 'dashboard'"
        updated = config.replace(old, new, 1)
        if updated != config:
            updated = updated.replace("passwordRecovery: false", "passwordRecovery: true", 1)
            files["mss-config.js"] = updated
    assets = {name: content.encode("utf-8") for name, content in files.items()}
    assets["mss-logo.png"] = logo
    changed = {}
    for name, content in sorted(assets.items()):
        destination = public / name
        if not destination.resolve().is_relative_to(public.resolve()):
            raise ValueError("Asset escapes public directory")
        for component in (destination, *destination.parents):
            if component == public:
                break
            if component.is_symlink():
                raise ValueError("Refusing symlinked frontend asset")
        if destination.exists() and not destination.is_file():
            raise ValueError("Asset path is not a regular file")
        if not destination.exists() or destination.read_bytes() != content:
            changed[name] = content
    destinations = {name: public / name for name in changed}
    if angular_config is not None:
        changed["angular.json"] = angular_config
        destinations["angular.json"] = angular_path
    result = {"changed": list(changed), "backup": None}
    if not apply or not changed:
        return result
    backup = Path(mkdtemp(prefix="frontend-backup-", dir=root))
    result["backup"] = str(backup)
    written = []
    try:
        for name, content in changed.items():
            destination = destinations[name]
            if destination.exists():
                saved = backup / name
                saved.parent.mkdir(parents=True, exist_ok=True)
                copy2(destination, saved)
        for name, content in changed.items():
            destination = destinations[name]
            destination.parent.mkdir(parents=True, exist_ok=True)
            written.append(name)
            destination.write_bytes(content)
    except BaseException:
        for name in reversed(written):
            destination = destinations[name]
            saved = backup / name
            if saved.is_file():
                copy2(saved, destination)
            else:
                destination.unlink(missing_ok=True)
        raise
    return result
