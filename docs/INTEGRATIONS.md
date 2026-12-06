# Frontend and backend interoperability

PyWeb is API-first. Any client capable of HTTP/JSON can consume its API. Official frontend starter kits target web applications only. `/openapi.json` provides machine-readable API contracts for client generators.

The JavaScript Vite starters use a same-origin `/api` proxy; for separate browser origins configure `CORS_ORIGINS=http://localhost:4200,http://localhost:3000` in `.env` and restart. Do not allow arbitrary origins for credentialed requests. Use HTTPS in deployment. Do not expose secrets in client code.

| Client | Integration |
|---|---|
| React, Vue, Svelte, JavaScript | Included Vite example sources |
| HTML / CSS | Included Jinja2 welcome page |
| Angular | Built-in Angular TypeScript starter, native CLI and API proxy |
| Next.js | Built-in Next.js TypeScript App Router and API proxy |
| Nuxt | Built-in Nuxt TypeScript starter and API proxy |
| .NET / Blazor | HttpClient |
| Spring Boot | Java RestClient example from `--frontend spring-boot` |
| Laravel PHP, Go, Rust, Node.js, Django, Flask | Standard server-to-server REST clients |

Example browser client: `await fetch('/api/health').then(r => r.json())`.

Example Spring Boot 3.2+:
```java
var client = org.springframework.web.client.RestClient.create("http://localhost:8000");
String status = client.get().uri("/api/health").retrieve().body(String.class);
```

Example PHP client: `file_get_contents('http://127.0.0.1:8000/api/health')` (development only; use a proper HTTP client in production).

Inertia, reactive components, production session-based authentication and OpenAPI client generation remain planned. Angular, Next and Nuxt include TypeScript registration/login/dashboard/logout demos. React/Vue/Svelte sources are JavaScript. All starter sources generate locally; npm dependencies require network access. Frontend builds are not verified locally.
