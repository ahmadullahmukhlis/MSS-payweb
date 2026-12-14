# Failure artifacts

Use capture_failure(browser, private_directory) around browser assertions to capture bounded console event types without message contents. Screenshots are opt-in because visible page content may be sensitive. Restrict access and retention of test artifacts. Capture failures never replace the original test exception. This helper intentionally omits HTML, cookies and network traces.
