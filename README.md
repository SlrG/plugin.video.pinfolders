# Pin Folders (`plugin.video.pinfolders`)

Kodi-Addon: eine Dateiansicht für Deine Videoquellen, in der angepinnte Ordner
immer oben stehen, unabhängig von der gewählten Sortierung. Ab Kodi 20.

Kodi erlaubt Addons nicht, die eingebaute Dateiliste umzusortieren. Die Pins
wirken deshalb nur in der Ansicht dieses Addons.

## Benutzung

- Videos → Video-Addons → Pin Folders öffnen (am besten als Favorit speichern).
- Kontextmenü auf einem Ordner: „Ordner anpinnen“ / „Ordner lösen“.
- In Kodis eigener Dateiliste gibt es ebenfalls „Ordner anpinnen / lösen“.

## Skript beim Lösen

Standardmäßig ist die Funktion aus und kein Skript hinterlegt. In den
Einstellungen aktivieren und ein Skript wählen. Es läuft mit den Rechten von
Kodi, also nur eigene oder vertrauenswürdige Skripte wählen. Es bekommt den Ordnerpfad
als erstes und den Namen als zweites Argument, außerdem `KODI_PIN_PATH` und
`KODI_PIN_LABEL` als Umgebungsvariablen.

    #!/bin/sh
    echo "$(date) gelöst: $1" >> /storage/pins.log

- Netzwerkordner kommen als Kodi-Pfad an, z. B. `smb://nas/filme/`.
- `.py`-Skripte laufen in Kodi und bekommen nur die Argumente.
- `.bat`/`.cmd` (Windows) bekommen nur die Umgebungsvariablen.
- Die Ausgabe des letzten Laufs steht in
  `userdata/addon_data/plugin.video.pinfolders/hook.log` (nicht bei `.py`).

## Tests

    python3 tests/test_addon.py

## Lizenz

GPL-3.0-or-later, siehe [LICENSE.txt](LICENSE.txt).

## Markierung angepinnter Ordner

In den Einstellungen wählbar: keine, Stern im Namen oder Stern als Symbol
(Standard). Das Symbol erscheint nur, wenn der Skin die Eigenschaft
`ListItem.Property(ListIcon)` auswertet. Bei allen anderen Skins (z. B.
Estuary) steht der Stern automatisch im Namen. Am Skin wird nichts geändert.
