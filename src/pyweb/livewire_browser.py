"""Install the optional reactive browser transport."""
from pathlib import Path

def install(directory):
    from .livewire_dom import install_browser_bundle
    root=Path(directory).resolve(strict=True)
    install_browser_bundle(root, ("livewire.mjs",))
    return root/"livewire.mjs"
