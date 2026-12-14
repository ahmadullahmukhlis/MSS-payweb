# Explicit project installation

Use install(parent, name, kind='angular') to create an application in a trusted existing directory without changing the current process working directory. Existing directories are never overwritten. Newly created projects are removed on synchronous scaffold failure; generated .env starts with mode 0600. npm installation is opt-in and executes trusted package lifecycle scripts. This is not a crash-atomic filesystem transaction or a general package manager.
