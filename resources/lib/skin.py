"""Finds out what the active skin can show. The skin is only read, never changed."""
import glob
import os

import xbmcgui
import xbmcvfs

HOME = 10000
CACHE = 'pinfolders.listicon'


def shows_list_icon():
    """True if the skin uses ListItem.Property(ListIcon) for its list icons"""
    files = glob.glob(os.path.join(
        glob.escape(xbmcvfs.translatePath('special://skin/')), '*', '*.xml'))
    try:
        # Changes with another skin and with an update of the skin
        state = '%s|%d|%s' % (os.path.dirname(files[0]), len(files),
                              max(os.stat(name).st_mtime for name in files))
        window = xbmcgui.Window(HOME)
        cached = window.getProperty(CACHE)
        if cached[1:] == state:
            return cached[0] == '1'
        found = any(uses_list_icon(name) for name in files)
        window.setProperty(CACHE, ('1' if found else '0') + state)
        return found
    except (IndexError, OSError):
        return False


def uses_list_icon(name):
    with open(name, 'rb') as handle:
        return b'listitem.property(listicon)' in handle.read().lower()
