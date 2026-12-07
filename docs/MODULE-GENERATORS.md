# Module generators

Run these commands inside an existing PyWeb application:

```bash
pyweb make:resource ProductResource
pyweb make:observer ProductObserver
pyweb make:validator ProductValidator
```

Files are generated under app/resources, app/observers and app/requests respectively. The resource exposes only an integer ID until the public schema is extended. The observer is a template: implement the callback and register it explicitly with observe(). The validator starts with an empty schema and rejects undeclared fields. Extend the schema before using it with real requests. Existing files are never overwritten. No automatic observer registration or route generation is performed.
