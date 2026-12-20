# Console spinners

Use `with self.spinner('Importing records'):` in a synchronous custom Command. A terminal spinner updates while the operation runs and joins its worker thread on exit. Redirected output and disabled ANSI use a plain-text start and result instead. The default stream is stderr. Exceptions propagate and are labeled FAILED. Avoid writing to the spinner stream while animation is active. The helper does not run application work asynchronously. Tests cover cleanup, noninteractive output, errors and interval validation.
