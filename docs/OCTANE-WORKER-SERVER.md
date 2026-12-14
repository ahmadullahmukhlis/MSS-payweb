# Add bounded multi-worker production server configuration

Production Uvicorn worker configuration with request recycling, concurrency bounds, keep-alive and graceful shutdown. Defaults to loopback and disables untrusted proxy headers. Example: from pyweb.octane_server import ServerConfig, serve; serve('main:app', config=ServerConfig(workers=4)). Call only under a main guard. Run behind a configured TLS reverse proxy; this is not an application-server parity or load-test certification.
