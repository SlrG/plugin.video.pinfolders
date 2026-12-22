import os

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

from . import hook
from .store import Store

ADDON = xbmcaddon.Addon('plugin.video.pinfolders')
PROFILE = xbmcvfs.translatePath(ADDON.getAddonInfo('profile'))


def text(number):
    return ADDON.getLocalizedString(number)


def log(message, level=xbmc.LOGINFO):
    xbmc.log('[plugin.video.pinfolders] %s' % message, level)


def notify(message, icon=xbmcgui.NOTIFICATION_INFO):
    xbmcgui.Dialog().notification(ADDON.getAddonInfo('name'), message, icon, 3000)


def open_store():
    return Store(os.path.join(PROFILE, 'pins.json'))


def refresh():
    # Only our own listing depends on the pins
    if xbmc.getInfoLabel('Container.PluginName') == 'plugin.video.pinfolders':
        xbmc.executebuiltin('Container.Refresh')


def toggle(path, label):
    store = open_store()
    if not store.is_pinned(path):
        store.pin(path, label)
        notify(text(30010) % label)
        refresh()
        return

    if ADDON.getSettingBool('confirm_unpin') and not xbmcgui.Dialog().yesno(
            ADDON.getAddonInfo('name'), text(30012) % label):
        return
    store.unpin(path)
    notify(text(30011) % label)
    refresh()
    run_hook(path, label)


def run_hook(path, label):
    script = ADDON.getSettingString('hook_script')
    if not ADDON.getSettingBool('hook_enabled') or not script:
        return
    script = xbmcvfs.translatePath(script)
    try:
        code = hook.run(script, path, label, os.path.join(PROFILE, 'hook.log'))
    except OSError as error:
        log('Hook %s could not be started: %s' % (script, error), xbmc.LOGERROR)
        notify(text(30013), xbmcgui.NOTIFICATION_ERROR)
        return
    if code:
        log('Hook %s ended with exit code %s, see hook.log' % (script, code),
            xbmc.LOGERROR)
        notify(text(30014) % code, xbmcgui.NOTIFICATION_ERROR)
    if code is not None:
        refresh()  # the script may have moved or deleted the folder
