# MSS PyWeb Mix

Build the matching companion wheel using `python -m build packages/mix`. Install it alongside the core. Node.js and npm must be installed independently.

```python
from pathlib import Path
from mss_pyweb_mix import AssetBuild, versioned_asset

assets = AssetBuild(Path("."), project="frontend", output="dist")
assets.run()
manifest = assets.manifest(["app.js", "app.css"])
print(versioned_asset(manifest, "app.js"))
```

Configure trusted npm scripts and install locked dependencies before building. The example assumes those filenames actually exist; choose the actual output paths for your frontend compiler. The generated URLs assume the output directory is mounted at the static URL root. Store or serialize the returned manifest in your deployment process. The implementation hashes explicitly selected asset contents and validates path and size limits. It does not modify npm configuration or expose arbitrary files. Run only on trusted workspaces without concurrent untrusted writers; npm scripts execute application-owned code.

This implements build orchestration and versioned asset URLs, not all Laravel Mix Webpack fluent transformations, hot reload, preprocessors or JavaScript API compatibility. No real npm build was executed as part of this PR. Core tests and wheel verification remain CI gates.
