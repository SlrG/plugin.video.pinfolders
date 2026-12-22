"""Persistent list of pinned folders."""
import json
import os
import re


def key(path):
    """Identity of a folder: no credentials, no trailing slash.

    Kodi hands out the same SMB folder with or without user:password@.
    """
    path = re.sub(r'^([a-z0-9+.-]+://)[^/@]*@', r'\1', path, flags=re.I)
    return path.rstrip('/\\') or path


class Store:
    def __init__(self, filename):
        self.filename = filename
        self.pins = []
        if os.path.exists(filename):
            # A damaged file raises here on purpose: carrying on with an empty
            # list would overwrite the user's pins on the next change.
            with open(filename, encoding='utf-8') as handle:
                self.pins = json.load(handle)

    def _save(self):
        os.makedirs(os.path.dirname(self.filename), exist_ok=True)
        temp = self.filename + '.tmp'
        with open(temp, 'w', encoding='utf-8') as handle:
            json.dump(self.pins, handle, ensure_ascii=False, indent=1)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, self.filename)

    def keys(self):
        return {key(pin['path']) for pin in self.pins}

    def is_pinned(self, path):
        return key(path) in self.keys()

    def pin(self, path, label):
        if not self.is_pinned(path):
            self.pins.append({'path': path, 'label': label})
            self._save()

    def unpin(self, path):
        self.pins = [pin for pin in self.pins if key(pin['path']) != key(path)]
        self._save()
