"""Match child-process user settings to its actual Linux account."""
import os
from pathlib import Path
import pwd


def for_current_user(source=None):
    environment = dict(os.environ if source is None else source)
    account = pwd.getpwuid(os.geteuid())
    if environment.get('HOME') != account.pw_dir:
        environment['HOME'] = account.pw_dir
        environment['XDG_CONFIG_HOME'] = str(Path(account.pw_dir) / '.config')
    environment['USER'] = account.pw_name
    environment['LOGNAME'] = account.pw_name
    return environment
