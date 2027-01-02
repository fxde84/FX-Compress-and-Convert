# FX Compress & Convert in Bildern

**Deutsch** · [English](en/gallery.md) · [Startseite](../README.de.md) · [Windows-Handbuch](handbuch.md)

Die Aufnahmen zeigen die Windows-App aus dem [Versionsvorschlag für 0.3.0-rc.1](https://github.com/fxde84/FX-Compress-and-Convert/pull/52). Im [stabilen Download 0.2.0](https://github.com/fxde84/FX-Compress-and-Convert/releases/tag/v0.2.0) fehlen noch die OBS-Kopie, der AVIF-Import und die AVIF-Bytegrenze.

[Bildstapel vorbereiten](#bildstapel-vorbereiten) · [Bilder vergleichen](#bilder-vergleichen) · [Stapel prüfen](#stapel-prüfen) · [Tonspur einer OBS-Aufnahme wählen](#tonspur-einer-obs-aufnahme-wählen) · [Audio umwandeln](#audio-umwandeln) · [AVIF-Bilder öffnen](#avif-bilder-öffnen) · [Dateigröße begrenzen](#dateigröße-begrenzen)

## Bildstapel vorbereiten

Öffne einen Ordner oder ein ZIP und markiere die gewünschten Bilder. Wähle **In WebP umwandeln · Auflösung behalten** und einen Zielordner. Klicke auf **Vorschau erstellen** und prüfe rechts die Dateinamen und Maße vor dem Export.

![Sechs ausgewählte PNG-Dateien mit den geplanten WebP-Ausgaben](screenshots/bilder-dunkel-de.png)

## Bilder vergleichen

Öffne die **Bildvorschau** einer geplanten Variante. Vergleiche bei gleicher Vergrößerung feine Details wie die Nähte am Raumanzug. Die Dateigrößen stehen unter den Namen. Nach dem Export öffnet **Bilder vergleichen** die gespeicherte Ausgabe.

![PNG-Original und WebP-Vorschau bei zweifacher Vergrößerung auf schwarzem Grund](screenshots/vergleich-dunkel-de.png)

## Stapel prüfen

Klicke nach dem Export auf **Prüfbogen öffnen**. Wechsle bei transparenten Bildern den Hintergrund, um die Kanten zu prüfen. Filtere nach Status und verwende **Dateien erneut prüfen**, wenn du im Zielordner etwas geändert hast.

![Prüfbogen mit sechs WebP-Ausgaben in Originalgröße auf hellem Grund](screenshots/pruefbogen-dunkel-de.png)

## Tonspur einer OBS-Aufnahme wählen

Für eine kompatible H.264-MP4 wählst du **MP4** und **Nur übernehmen**. Im Beispiel bleibt nur die zweite AAC-Spur mit dem Mikrofon erhalten. Die Spielspur entfällt. Soll die App bei einer zu großen Kopie neu kodieren dürfen, wähle **Übernehmen, falls passend** und trage dein Uploadlimit ein.

![MP4-Export ohne Neukodierung mit Mikrofonspur 2 und ohne Uploadlimit](screenshots/videoexport-dunkel-de.png)

## Audio umwandeln

Füge unter **Audio** eine WAV-Datei hinzu. Wähle **MP3** und eine Zielbitrate, hier 128 kbit/s. Prüfe den Zielpfad und klicke auf **Export prüfen**. Nach dem Export siehst du rechts, wie viel Platz die MP3-Datei spart.

![WAV-Aufnahme nach dem Export als MP3 mit 128 kbit/s und Größenvergleich](screenshots/audioexport-dunkel-de.png)

## AVIF-Bilder öffnen

Öffne einen Ordner mit statischen AVIF-Bildern. Wähle links im Formatfilter **AVIF** und in der Mitte das gewünschte Ausgabeformat, hier **WebP**. Prüfe eine Variante in der Bildvorschau, bevor du den ganzen Stapel exportierst.

![Sechs AVIF-Quelldateien mit einer Vorschau der geplanten WebP-Dateien](screenshots/avif-import-dunkel-de.png)

## Dateigröße begrenzen

Wähle **AVIF** als Ausgabeformat und öffne **Weitere Variantenoptionen**. Das Limit von 6.000 Byte gilt für jede Datei einzeln. Im Qualitätsbereich 20–90 erreicht `Astronaut.avif` bei Qualität 61 eine Größe von 5.823 Byte. Passt keine getestete Stufe, überspringt die App diese Ausgabe.

![AVIF-Export mit Dateigrößenlimit und gewählter Qualität je Bild](screenshots/avif-limit-dunkel-de.png)
