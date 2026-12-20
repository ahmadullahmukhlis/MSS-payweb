# Console progress

Custom Command subclasses can use `with self.progress(len(items), label='Import') as bar:` and call `bar.advance()` after each successfully processed item. Progress is bounded and reports incomplete or failed operations without swallowing exceptions. Interactive terminals update one line; redirected output receives initial and final lines. Use `with self.status('Preparing'):` for indeterminate synchronous work. These helpers write to stderr by default, leaving stdout available for machine-readable results. No background thread or animated spinner is required.
