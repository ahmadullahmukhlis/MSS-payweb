"""Generate a loopback-only Caddy configuration for local development."""
from dataclasses import dataclass
from pathlib import Path
import re
from itertools import islice

@dataclass(frozen=True)
class Site:
    domain: str
    upstream_port: int
    https: bool = True

    def __post_init__(self):
        if not isinstance(self.domain, str) or len(self.domain) > 253 or not re.fullmatch(
            r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+test", self.domain):
            raise ValueError("Use a lowercase .test domain")
        if type(self.upstream_port) is not int or not 1024 <= self.upstream_port <= 65535:
            raise ValueError("Invalid local backend port")
        if type(self.https) is not bool:
            raise TypeError("Expected HTTPS flag")

def configuration(sites, *, https_port=8443, http_port=8080):
    if isinstance(sites, (str, bytes)):
        raise ValueError("Expected site inventory")
    sites = tuple(islice(sites, 65))
    if not 1 <= len(sites) <= 64 or any(not isinstance(site, Site) for site in sites):
        raise ValueError("Invalid site inventory")
    if len({site.domain for site in sites}) != len(sites):
        raise ValueError("Duplicate local domain")
    if any(type(port) is not int or not 1024 <= port <= 65535 for port in (http_port, https_port)) or http_port == https_port:
        raise ValueError("Invalid proxy ports")
    if any(site.upstream_port in (http_port, https_port) for site in sites):
        raise ValueError("Proxy loop")
    blocks = ["{\n  admin off\n  auto_https disable_redirects\n  skip_install_trust\n}"]
    for site in sorted(sites, key=lambda value: value.domain):
        scheme, port = ("https", https_port) if site.https else ("http", http_port)
        lines = [f"{scheme}://{site.domain}:{port} {{", "  bind 127.0.0.1"]
        if site.https:
            lines.append("  tls internal")
        lines.extend([f"  reverse_proxy 127.0.0.1:{site.upstream_port}", "}"])
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) + "\n"

def hosts_entries(sites):
    if isinstance(sites, (str, bytes)):
        raise ValueError("Expected site inventory")
    values = tuple(islice(sites, 65))
    if not 1 <= len(values) <= 64:
        raise ValueError("Invalid site inventory")
    if any(not isinstance(site, Site) for site in values):
        raise TypeError("Expected local sites")
    if len({site.domain for site in values}) != len(values):
        raise ValueError("Duplicate local domain")
    return "\n".join("127.0.0.1 " + name for name in sorted({site.domain for site in values})) + "\n"

def site_inventory(sites, *, https_port=8443, http_port=8080):
    if isinstance(sites,(str,bytes)):
        raise ValueError("Expected site inventory")
    sites=tuple(islice(sites,65))
    configuration(sites,https_port=https_port,http_port=http_port)
    return tuple({"domain":s.domain,"upstream_port":s.upstream_port,
                  "https":s.https,"url":f"{'https' if s.https else 'http'}://{s.domain}:{https_port if s.https else http_port}"}
                 for s in sorted(sites,key=lambda s:s.domain))

def site_url(sites,domain,**ports):
    for row in site_inventory(sites,**ports):
        if row["domain"]==domain:return row["url"]
    raise LookupError("Unknown local site")

def write_configuration(directory, sites, **ports):
    content = configuration(sites, **ports)
    root = Path(directory).resolve(strict=True)
    if not root.is_dir():
        raise NotADirectoryError(root)
    path = root / "Caddyfile"
    with path.open("x", encoding="utf-8") as file:
        file.write(content)
    return path
