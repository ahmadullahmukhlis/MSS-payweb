# Interactive CLI prompts

Run pyweb new:interactive in a terminal. The wizard validates the project name, lets you select an existing frontend starter, and asks for confirmation before creating any project files. The default frontend is html; the default confirmation is no. It never automatically installs npm packages or overwrites a project. Use pyweb new NAME --frontend KIND for unattended builds.

Use Prompts from pyweb.prompts in application commands. text() accepts required, default and validate (a trusted predicate); confirm() accepts yes/no; select() and multiselect() return option keys from a trusted ordered mapping of keys to labels. multiselect accepts comma-separated option numbers with explicit minimum and maximum. Invalid input retries up to the configured attempt limit, then raises PromptCancelled. EOF and Ctrl-C cancel; the wizard returns exit status 130 on cancellation. Noninteractive input fails closed unless an explicit valid default was supplied. Password input uses getpass with echo fallback disabled and has no noninteractive default; never pass secrets as command-line arguments or print returned passwords. The optional secret_reader is trusted dependency injection for testing, not an alternative secure terminal implementation.

    from pyweb.prompts import Prompts
    prompts = Prompts()
    name = prompts.text('Name')
    if prompts.confirm('Continue', default=False):
        print('Proceed with the authorized operation')

This is a portable line-oriented subset of Laravel Prompts, not its complete terminal UI. Searchable menus, autocomplete, spinners, progress bars, arrow-key navigation and tables remain distinct enhancements. Seven local regression tests cover the implemented APIs and real project scaffolding. Physical terminal behavior across platforms remains an integration check.
