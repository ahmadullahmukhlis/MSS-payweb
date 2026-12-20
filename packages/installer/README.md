# MSS PyWeb Installer

Independent CLI distribution for the existing safe project scaffold installer. It does not change the existing pyweb new command.

```bash
pyweb-installer frontends
pyweb-installer new ecommerce --parent . --frontend html
```

Choose an existing trusted parent directory. Existing projects are not overwritten. Frontend dependencies are not installed unless --install-frontend is selected. The matching core wheel provides all project templates. Build with python -m build packages/installer. Install matching core and companion wheels. Not yet published to PyPI.
