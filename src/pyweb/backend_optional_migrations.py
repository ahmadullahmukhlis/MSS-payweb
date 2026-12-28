"""Copy only explicitly selected optional starter migrations.

This operation never connects to a database, runs migrations, or changes
migration history. Stop concurrent project generation before applying.
"""
import ast
from pathlib import Path
from importlib.resources import files

MIGRATIONS={"redis-outbox":"0017_redis_job_outbox.py",
            "experiments":"0018_variant_assignments.py",
            "profile-photos":"0017_profile_photos.py",
            "scoped-features":"0019_scoped_feature_assignments.py",
            "authorization":"0019_authorization_schema.py",
            "notification-inbox":"0020_notification_read_states.py",
            "notification-content":"0021_notification_content.py",
            "notification-preferences":"0022_notification_preferences.py"}
ANCHOR="0015_ecosystem_services.py"

def validate_migration_siblings(folder,filename,templates):
    """Allow only exact shipped same-number migrations, not custom siblings."""
    prefix=filename.split("_",1)[0]+"_"
    for sibling in folder.iterdir():
        if sibling.name==filename or not sibling.name.startswith(prefix):continue
        if (sibling.name not in MIGRATIONS.values() or sibling.is_symlink()
                or not sibling.is_file()
                or sibling.read_bytes()!=templates.joinpath(sibling.name+".tmpl").read_bytes()):
            raise ValueError(f"Migration number collision: {prefix.rstrip('_')}")

def install_optional_migrations(root,features,*,apply=False):
    if (not isinstance(features,(tuple,list)) or not 1<=len(features)<=len(MIGRATIONS)
            or any(not isinstance(name,str) or name not in MIGRATIONS for name in features)
            or len(set(features))!=len(features) or type(apply) is not bool):
        raise ValueError("Invalid migration selection")
    root=Path(root).resolve(strict=True)
    main=root/"main.py"
    database=root/"database"
    folder=database/"migrations"
    if any(p.is_symlink() for p in (main,database,folder)) or not main.is_file() or not folder.is_dir():
        raise ValueError("Expected generated project and regular migration directory")
    templates=files("pyweb").joinpath("templates","application","database","migrations")
    anchor=folder/ANCHOR
    if (anchor.is_symlink() or not anchor.is_file()
            or anchor.read_bytes()!=templates.joinpath(ANCHOR+".tmpl").read_bytes()):
        raise ValueError("Unrecognized ecosystem migration; review manually")
    if 'notification-content' in features and 'notification-inbox' not in features:
        dependency=folder/MIGRATIONS['notification-inbox']
        if dependency.is_symlink() or not dependency.is_file() or dependency.read_bytes()!=templates.joinpath(dependency.name+'.tmpl').read_bytes():
            raise ValueError('Install notification-inbox migration first or select both features')
    planned=[]
    unchanged=[]
    for filename in sorted(MIGRATIONS[name] for name in features):
        destination=folder/filename
        if destination.is_symlink():raise ValueError("Refusing symlinked migration")
        content=templates.joinpath(filename+".tmpl").read_bytes()
        ast.parse(content)
        # A differently named migration using the same number may belong to
        # the application. Never guess the correct relative ordering.
        validate_migration_siblings(folder,filename,templates)
        if destination.exists():
            if not destination.is_file() or destination.read_bytes()!=content:
                raise ValueError("Custom migration exists; review manually")
            unchanged.append(destination.relative_to(root).as_posix())
        else:planned.append((destination,content))
    if apply:
        created=[]
        try:
            for path,content in planned:
                with path.open("xb") as stream:
                    created.append(path)
                    stream.write(content)
        except BaseException:
            for path in reversed(created):path.unlink(missing_ok=True)
            raise
    return {"changed":[p.relative_to(root).as_posix() for p,_ in planned],"unchanged":unchanged,
            "applied":apply}
