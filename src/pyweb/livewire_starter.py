"""Install an editable, opt-in Livewire application starter."""
from pathlib import Path
from importlib.resources import files

HOOK = "\n# MSS Livewire starter\nfrom app.livewire_starter import mount as mount_livewire_starter\nmount_livewire_starter(app, auth, db)\n"


def install(root):
    root = Path(root).resolve(strict=True)
    main = root / "main.py"
    if not main.is_file() or not (root / "app").is_dir():
        raise ValueError("Run inside a PyWeb application")
    original = main.read_text(encoding="utf-8")
    if "mount_livewire_starter" in original:
        raise ValueError("Livewire starter already installed")
    assets = files("pyweb").joinpath("templates")
    payloads = {
        "app/livewire_starter.py": assets.joinpath("livewire_starter", "routes.py.tmpl").read_bytes(),
        "resources/views/livewire/index.html": assets.joinpath("livewire_starter", "index.html.tmpl").read_bytes(),
        "public/livewire-starter/app.mjs": assets.joinpath("livewire_starter", "app.mjs.tmpl").read_bytes(),
        "public/livewire-starter/style.css": assets.joinpath("livewire_starter", "style.css.tmpl").read_bytes(),
        "public/livewire-starter/mss-logo.png": assets.joinpath("livewire_starter", "mss-logo.png").read_bytes(),
        "public/livewire-starter/livewire.mjs": assets.joinpath("livewire", "client.mjs.tmpl").read_bytes(),
        "public/livewire-starter/livewire-dom.mjs": assets.joinpath("livewire_dom", "controller.mjs.tmpl").read_bytes(),
    }
    for name in payloads:
        target = root / name
        if not target.resolve().is_relative_to(root) or target.exists() or target.is_symlink():
            raise ValueError("Cannot overwrite " + name)
    created = []
    try:
        for name, data in payloads.items():
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                created.append(target)
                stream.write(data)
        main.write_text(original + HOOK, encoding="utf-8")
    except BaseException:
        for path in reversed(created):
            path.unlink(missing_ok=True)
        if main.read_text(encoding="utf-8") != original:
            main.write_text(original, encoding="utf-8")
        raise
    return root / "resources/views/livewire/index.html"
