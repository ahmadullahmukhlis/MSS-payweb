# Add immutable JSON content negotiation for service clients

ServiceHttp.accept_json returns a fluent clone with an application/json Accept header, preserving other configured headers and leaving the original client unchanged.
