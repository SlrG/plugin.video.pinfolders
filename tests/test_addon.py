"""Run: python3 tests/test_addon.py   (Kodi itself is replaced by stubs)"""
import os
import sys
import tempfile
import unittest
from unittest import mock
from xml.etree import ElementTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for module in ('xbmc', 'xbmcaddon', 'xbmcgui', 'xbmcplugin', 'xbmcvfs'):
    sys.modules[module] = mock.MagicMock()
sys.modules['xbmcvfs'].translatePath = lambda path: path
sys.path.insert(0, ROOT)

from resources.lib import actions, hook, skin, store, view  # noqa: E402


class PinTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.file = os.path.join(self.temp.name, 'profile', 'pins.json')

    def test_store(self):
        pins = store.Store(self.file)
        pins.pin('smb://u:p@nas/tv/Ä/', 'Ä')
        again = store.Store(self.file)
        self.assertTrue(again.is_pinned('smb://nas/tv/Ä'))
        again.unpin('smb://nas/tv/Ä/')
        self.assertEqual(store.Store(self.file).pins, [])

    def run_hook(self, content, mode):
        script = os.path.join(self.temp.name, 'h.sh')
        with open(script, 'w') as handle:
            handle.write(content)
        os.chmod(script, mode)
        log = os.path.join(self.temp.name, 'hook.log')
        with mock.patch.object(hook.xbmc.Monitor(), 'waitForAbort', return_value=False):
            code = hook.run(script, "/a/it's $(x) & b/", 'L', log)
        with open(log) as handle:
            return code, handle.read()

    def test_hook(self):
        for mode in (0o644, 0o755):
            self.assertEqual(self.run_hook('#!/bin/sh\nprintf "%s|%s" "$1" "$KODI_PIN_LABEL"\nexit 3\n', mode),
                             (3, "/a/it's $(x) & b/|L"))

    def test_view_puts_pins_first(self):
        pins = store.Store(self.file)
        pins.pin('/v/Z/', 'Z')
        listing = [{'file': '/v/a.mkv', 'label': 'a.mkv', 'filetype': 'file'},
                   {'file': '/v/B/', 'label': 'B', 'filetype': 'directory'},
                   {'file': '/v/Z/', 'label': 'Z', 'filetype': 'directory'}]
        plugin = view.xbmcplugin
        items = []
        view.xbmcgui.ListItem.side_effect = lambda *a, **k: items.append(mock.MagicMock()) or items[-1]
        with mock.patch.object(actions, 'open_store', return_value=pins), \
                mock.patch.object(view, 'rpc', return_value={'files': listing}):
            view.run(['x', '1', '?action=list&path=%2Fv%2F'])
        entries = plugin.addDirectoryItems.call_args[0][1]
        self.assertIn('Z', entries[0][0])
        entries[0][1].setProperty.assert_called_with('SpecialSort', 'top')
        self.assertEqual({entry[0] for entry in entries if not entry[2]}, {'/v/a.mkv'})

    def test_marker_follows_the_skin(self):
        folder = os.path.join(self.temp.name, 'skin', 'xml')
        os.makedirs(folder)
        name = os.path.join(folder, 'Variables.xml')
        properties = {}
        window = mock.MagicMock()
        window.getProperty.side_effect = lambda key: properties.get(key, '')
        window.setProperty.side_effect = properties.__setitem__
        with mock.patch.object(skin.xbmcvfs, 'translatePath',
                               return_value=os.path.dirname(folder) + '/'), \
                mock.patch.object(skin.xbmcgui, 'Window', return_value=window), \
                mock.patch.object(actions.ADDON, 'getSettingInt') as setting:
            def write(content, time):
                with open(name, 'w') as handle:
                    handle.write(content)
                os.utime(name, (time, time))
            setting.return_value = view.MARK_ICON
            self.assertEqual(view.pin_marker(), view.MARK_NAME)  # no files
            write('<value>overlays/folder.png</value>', 1000)
            self.assertEqual(view.pin_marker(), view.MARK_NAME)
            write('<value>$INFO[ListItem.Property(ListIcon)]</value>', 2000)
            self.assertEqual(view.pin_marker(), view.MARK_ICON)
            with mock.patch.object(skin, 'uses_list_icon') as read:
                self.assertEqual(view.pin_marker(), view.MARK_ICON)
                read.assert_not_called()
            write('<value>overlays/folder.png</value>', 3000)  # skin update
            self.assertEqual(view.pin_marker(), view.MARK_NAME)
            for marker in (0, view.MARK_NAME):
                setting.return_value = marker
                self.assertEqual(view.pin_marker(), marker)

    def test_unpin_runs_hook_only_when_unpinning(self):
        pins = store.Store(self.file)
        with mock.patch.object(actions, 'open_store', return_value=pins), \
                mock.patch.object(actions, 'run_hook') as run, \
                mock.patch.object(actions.ADDON, 'getSettingBool', return_value=False), \
                mock.patch.object(actions, 'text', return_value='%s'):
            actions.toggle('/v/Z/', 'Z')
            run.assert_not_called()
            actions.toggle('/v/Z/', 'Z')
            run.assert_called_once_with('/v/Z/', 'Z')

    def test_script_needs_switch_and_file(self):
        for enabled, script, starts in ((False, '', False), (False, '/x.sh', False),
                                        (True, '', False), (True, '/x.sh', True)):
            with mock.patch.object(actions.ADDON, 'getSettingBool', return_value=enabled), \
                    mock.patch.object(actions.ADDON, 'getSettingString', return_value=script), \
                    mock.patch.object(hook, 'run', return_value=0) as run:
                actions.run_hook('/v/Z/', 'Z')
                self.assertEqual(run.called, starts, (enabled, script))

    def test_script_is_off_and_empty_by_default(self):
        root = ElementTree.parse(os.path.join(ROOT, 'resources', 'settings.xml'))
        defaults = {setting.get('id'): setting.findtext('default')
                    for setting in root.iter('setting')}
        self.assertEqual(defaults['hook_enabled'], 'false')
        self.assertFalse(defaults['hook_script'])


if __name__ == '__main__':
    unittest.main()
