"""Runs the user's script after a folder was unpinned."""
import os
import subprocess

import xbmc


def _quote(value):
    return '"%s"' % value.replace('\\', '\\\\').replace('"', '\\"')


def run(script, path, label, logfile):
    """Run the script. Returns its exit code, or None if Kodi runs it itself.

    Python scripts run inside Kodi (sys.argv[1:] = path, label), anything else
    as a process (arguments: path, label; also KODI_PIN_PATH, KODI_PIN_LABEL).
    """
    if script.lower().endswith('.py'):
        xbmc.executebuiltin('RunScript(%s)' % ','.join(
            _quote(value) for value in (script, path, label)))
        return None

    env = dict(os.environ, KODI_PIN_PATH=path, KODI_PIN_LABEL=label)
    if script.lower().endswith(('.bat', '.cmd')):
        # cmd.exe would interpret characters such as & in a folder name, so
        # batch files only get the environment variables.
        command = [script]
    elif os.access(script, os.X_OK):
        command = [script, path, label]
    else:
        command = ['/bin/sh', script, path, label]

    os.makedirs(os.path.dirname(logfile), exist_ok=True)
    with open(logfile, 'wb') as output:
        process = subprocess.Popen(command, env=env, stdin=subprocess.DEVNULL,
                                   stdout=output, stderr=subprocess.STDOUT)
        monitor = xbmc.Monitor()
        while process.poll() is None:
            if monitor.waitForAbort(0.2):
                break  # Kodi is closing; leave the script running
    return process.poll()
