# Source layout and starter kits

```text
src/pyweb/
  core.py                  Application, routing and container
  cli.py                   CLI and project commands
  scaffold.py              Application generation
  template_loader.py       Packaged source template loader
  localization.py          JSON catalogs and locale fallback
  templates/
    application/           Complete common application skeleton
      app/                 Controllers, models, jobs, services and policies
      bootstrap/           Bootstrap package
      config/              Configuration package
      database/            Migrations, factories and seeders
      lang/                English, Pashto, Dari/Persian examples
      resources/           Views, JavaScript and styles
      routes/              Web and API routes
      storage/             Application and framework storage
      tests/               Generated application smoke test
    frontends/
      angular/             Angular CLI starter
      react/               React + Vite
      vue/                 Vue + Vite
      svelte/              Svelte + Vite
      next/                Next.js
      nuxt/                Nuxt
      vanilla/             JavaScript + Vite
      spring-boot/         Backend integration example
```

Templates end in `.tmpl`; `dot_` encodes a leading dot in names to preserve dotfiles when packaging. The HTML and API selections share the application skeleton; they do not require Node.js. Each source template is copied into the generated project by the CLI. Application names are substituted in the common skeleton and a fresh secret is generated per project; `.env` is never shipped as a template. The package distribution includes all `.tmpl` files.

```bash
pyweb new demo --frontend angular
cd demo
pyweb migrate
pyweb dev
```

## Localization

Use flat JSON string catalogs, with lowercase locale filenames (for example `ps.json`, `fa.json`, `en.json`). The generated app registers a translator in its service container. Set the locale explicitly; this avoids process-global locale changes during concurrent requests. The fallback order is exact locale, primary language, configured fallback. Missing keys return the key.

```python
from pyweb import Translator
translator = Translator('lang', fallback='en')
print(translator.get('welcome', locale='ps-AF', name='Ahmad'))
```

Catalog strings are not HTML-safe by default; use your template engine's escaping for untrusted content. Automatic request locale selection and full pluralization are future work.

## REST resource routes

```python
from pyweb import Router
class Products:
    def index(self):
        return []
    def show(self, id: int):
        return {'id': id}
router = Router()
router.resource('/products', Products(), only=['index', 'show'])
```

Actions `index`, `store`, `show`, `update`, `destroy` map to GET, POST, GET, PUT and DELETE respectively. Controller methods keep FastAPI parameter validation and dependency injection. Route names are `products.index`, `products.show`, etc. Apply authorization, response models and database transactions explicitly; the helper does not create persistence or permission checks.

This is an alpha. Real npm builds, browser authentication, service integration tests and an independent security audit remain release gates.
