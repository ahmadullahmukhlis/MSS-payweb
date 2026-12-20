"""Optional local-only search service overlay for generated Compose projects."""
import json
import re
from pathlib import Path

def overlay(image, *, publish_port=None, healthcheck=False):
    if type(healthcheck) is not bool:
        raise ValueError('Expected boolean healthcheck option')
    if not isinstance(image, str) or not re.fullmatch(r"getmeili/meilisearch:v\d+\.\d+\.\d+",image):
        raise ValueError("Pin a Meilisearch version")
    if publish_port is not None and (type(publish_port) is not int or not 1024 <= publish_port <= 65535):
        raise ValueError("Invalid local port")
    service = {"image":image, "environment":{"MEILI_ENV":"production",
               "MEILI_MASTER_KEY":"${PYWEB_MEILI_MASTER_KEY:?Set a strong local search key}"},
               "volumes":["pyweb-search:/meili_data"],"restart":"unless-stopped"}
    if healthcheck:
        service["healthcheck"] = {"test": ["CMD", "curl", "--fail", "--silent", "http://127.0.0.1:7700/health"], "interval": "10s", "timeout": "5s", "retries": 5, "start_period": "20s"}
    if publish_port is not None:
        service["ports"]=[f"127.0.0.1:{publish_port}:7700"]
    return {"services":{"app":{"environment":{"MEILI_URL":"http://search:7700",
             "MEILI_API_KEY":"${PYWEB_MEILI_MASTER_KEY:?Set a strong local search key}"}},
             "search":service},"volumes":{"pyweb-search":{}}}

def write_overlay(root, image, *, publish_port=None, healthcheck=False):
    target=Path(root)/"compose.search.json"
    text=json.dumps(overlay(image,publish_port=publish_port,healthcheck=healthcheck),indent=2)+"\n"
    with target.open("x",encoding="utf-8") as file:
        file.write(text)
    return target
