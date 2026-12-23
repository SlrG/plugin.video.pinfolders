"""The file view: real folders, pinned ones first."""
import json
import re
from urllib.parse import parse_qsl, urlencode

import xbmc
import xbmcgui
import xbmcplugin

from . import actions, skin
from .store import key

BASE = 'plugin://plugin.video.pinfolders/'
PROPERTIES = ['title', 'playcount', 'resume', 'runtime', 'art', 'size',
              'lastmodified']
MARK_NAME, MARK_ICON = 1, 2
PINNED_ICON = 'special://home/addons/plugin.video.pinfolders/resources/media/pinned.png'
SORT_METHODS = (
    xbmcplugin.SORT_METHOD_LABEL,
    xbmcplugin.SORT_METHOD_DATE,
    xbmcplugin.SORT_METHOD_SIZE,
)


def url(**params):
    return BASE + '?' + urlencode(params)


def rpc(method, **params):
    response = json.loads(xbmc.executeJSONRPC(json.dumps(
        {'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params})))
    if 'error' in response:
        actions.log('%s failed: %s' % (method, response['error']), xbmc.LOGERROR)
        return None
    return response['result']


def natural(label):
    return [(0, int(part), '') if part.isdigit() else (1, 0, part)
            for part in re.split(r'(\d+)', label.casefold()) if part]


def read_root(store):
    result = rpc('Files.GetSources', media='video')
    if result is None:
        return None
    items = [dict(source, filetype='directory')
             for source in result.get('sources') or []]
    if actions.ADDON.getSettingBool('pins_on_start'):
        known = {key(item['file']) for item in items}
        items += [{'file': pin['path'], 'label': pin['label'],
                   'filetype': 'directory'}
                  for pin in store.pins if key(pin['path']) not in known]
    return items


def read_folder(path):
    result = rpc('Files.GetDirectory', directory=path, media='video',
                 properties=PROPERTIES)
    return None if result is None else result.get('files') or []


def pin_marker():
    marker = actions.ADDON.getSettingInt('pin_marker')
    if marker == MARK_ICON and not skin.shows_list_icon():
        # The icon would not be visible in the lists of this skin
        return MARK_NAME
    return marker


def build(item, marker=None):
    """marker is None for everything that is not pinned"""
    pinned = marker is not None
    path, label = item['file'], item['label']
    is_folder = item.get('filetype') == 'directory'
    listitem = xbmcgui.ListItem(label, offscreen=True)
    art = {name: image for name, image in (item.get('art') or {}).items() if image}
    listitem.setArt(dict(
        {'icon': 'DefaultFolder.png' if is_folder else 'DefaultVideo.png'}, **art))
    if item.get('lastmodified'):
        listitem.setDateTime(item['lastmodified'].replace(' ', 'T'))

    if is_folder:
        if '://' in path and path.split('://')[0] in ('plugin', 'addons', 'videodb', 'library'):
            return path, listitem, True
        name = label
        if pinned:
            listitem.setProperty('SpecialSort', 'top')
            if marker == MARK_NAME:
                listitem.setLabel('\u2605 %s' % label)
            elif marker == MARK_ICON:
                listitem.setArt({'icon': PINNED_ICON})
                listitem.setProperty('ListIcon', PINNED_ICON)
        listitem.addContextMenuItems([(
            actions.text(30002 if pinned else 30001),
            'RunPlugin(%s)' % url(action='toggle', path=path, label=name))])
        return url(action='list', path=path), listitem, True

    listitem.setProperty('IsPlayable', 'true')
    if item.get('size', 0) > 0:
        listitem.setInfo('video', {'size': item['size']})
    tag = listitem.getVideoInfoTag()
    if item.get('runtime'):
        tag.setDuration(item['runtime'])
    if item.get('playcount'):
        tag.setPlaycount(item['playcount'])
    resume = item.get('resume') or {}
    if resume.get('position'):
        tag.setResumePoint(resume['position'], resume.get('total', 0))
    return path, listitem, False


def show(handle, path):
    store = actions.open_store()
    items = read_folder(path) if path else read_root(store)
    if items is None:
        actions.notify(actions.text(30015), xbmcgui.NOTIFICATION_ERROR)
        xbmcplugin.endOfDirectory(handle, succeeded=False)
        return
    pins = store.keys()
    # Kodi keeps the order we give among pinned folders
    rows = sorted(((item, item.get('filetype') == 'directory'
                    and key(item['file']) in pins) for item in items),
                  key=lambda row: (not row[1], natural(row[0]['label'])))
    marker = pin_marker() if any(pinned for _, pinned in rows) else None
    entries = [build(item, marker if pinned else None) for item, pinned in rows]
    xbmcplugin.addDirectoryItems(handle, entries, len(entries))
    for method in SORT_METHODS:
        xbmcplugin.addSortMethod(handle, method)
    if path:
        # Show the folder name like Kodi's own file view
        xbmcplugin.setPluginCategory(handle, re.split(r'[/\\]', key(path))[-1])
    xbmcplugin.setContent(handle, 'files')
    xbmcplugin.endOfDirectory(handle, cacheToDisc=False)


def run(argv):
    params = dict(parse_qsl(argv[2].lstrip('?')))
    if params.get('action') == 'toggle':
        actions.toggle(params['path'], params['label'])
    else:
        show(int(argv[1]), params.get('path'))
