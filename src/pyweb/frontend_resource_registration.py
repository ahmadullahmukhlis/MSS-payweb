"""Register generated frontend resources without modifying application authorization."""
import json
import os
import re
import tempfile
from pathlib import Path

SLUG = re.compile(r"[a-z][a-z0-9_-]{0,127}")


def register_frontend_resource(root, slug, label=None):
    root = Path(root).resolve()
    if not (root / "main.py").is_file():
        raise ValueError("Run inside a PyWeb project")
    if not isinstance(slug, str) or not SLUG.fullmatch(slug):
        raise ValueError("Invalid resource slug")
    label = label if label is not None else slug.replace("-", " ").replace("_", " ").title()
    if not isinstance(label, str) or not label.strip() or len(label) > 120:
        raise ValueError("Invalid resource label")
    public = root / "frontend/public"
    config = public / "mss-config.js"
    module = public / "resources" / (slug + ".js")
    for path in (config, module):
        if not path.is_file() or not path.resolve().is_relative_to(root) or any(p.is_symlink() for p in (path, *path.parents) if p != root and p.is_relative_to(root)):
            raise ValueError("Expected installed shared frontend and generated resource")
    source = config.read_text(encoding="utf-8")
    # Only edit the framework's JSON-compatible registry; never evaluate JavaScript.
    pattern = re.compile(r"(?m)^([ \t]*resources:\s*Object\.freeze\()([^\n]*)(\),[^\n]*$)")
    matches = list(pattern.finditer(source))
    if len(matches) != 1:
        raise ValueError("Expected exactly one JSON-compatible resources registry")
    match = matches[0]
    try:
        entries = json.loads(match.group(2))
    except ValueError as error:
        raise ValueError("Convert the resources registry to JSON before using this command") from error
    if not isinstance(entries, list) or len(entries) > 1000:
        raise ValueError("Invalid resources registry")
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("slug"), str) or not SLUG.fullmatch(entry["slug"]) or entry["slug"] in seen or not isinstance(entry.get("label"), str) or not entry["label"].strip() or len(entry["label"]) > 120:
            raise ValueError("Invalid or duplicate registry entry")
        seen.add(entry["slug"])
    if slug in seen:
        if next(item for item in entries if item["slug"] == slug)["label"] != label:
            raise ValueError("Resource already registered with a different label")
        return False
    if len(entries) >= 1000:
        raise ValueError("Resource registry is full")
    entries.append({"slug": slug, "label": label})
    updated = source[:match.start(2)] + json.dumps(entries, ensure_ascii=True) + source[match.end(2):]
    fd, temporary = tempfile.mkstemp(prefix=".mss-config-", dir=config.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(updated)
        os.chmod(temporary, config.stat().st_mode & 0o777)
        if config.read_text(encoding="utf-8") != source:
            raise ValueError("Resource configuration changed; retry registration")
        os.replace(temporary, config)
    finally:
        Path(temporary).unlink(missing_ok=True)
    return True
