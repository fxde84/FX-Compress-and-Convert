# Roadmap für FX Compress & Convert

**Deutsch** · [English](docs/en/roadmap.md) · [Zurück zur Startseite](README.de.md) · [Veröffentlichte Versionen](https://github.com/fxde84/FX-Compress-and-Convert/releases)

## Version 0.2.0

Welche Funktionen 0.2.0 enthält, steht in den [Versionshinweisen](https://github.com/fxde84/FX-Compress-and-Convert/releases/tag/v0.2.0).

| Vorhaben | Was du damit machen kannst |
| --- | --- |
| [Bilder bearbeiten](docs/handbuch.md#fotos-drehen-und-zuschneiden) | Für ein Foto einen quadratischen Ausschnitt und ein breites Banner festlegen. Jede Ausgabe kann eine eigene Drehung und einen eigenen Ausschnitt haben. Die kompakte Ergebnisansicht erleichtert die Kontrolle im Stapel. |
| [Metadaten](docs/handbuch.md#metadaten-bearbeiten) | Dateien aus den Bereichen Bilder, Video und Audio gemeinsam durchsuchen, unterstützte Angaben ändern und die gewählte Datei als Kopie speichern. |
| [Verlustfreie WebP-Ausgabe](docs/handbuch.md#webp-verlustfrei-vergleichen) | Zwei Einstellungen direkt vergleichen. Die Anzeige trennt die Größe gegenüber der Quelle von der zusätzlichen Ersparnis gegenüber „Gründlich“. |
| [Große Bildaufträge über MCP](docs/mcp.md#große-bildaufträge) | Den Ordnerzugriff prüfen, einen langen Plan seitenweise lesen und nach einer Unterbrechung nur fehlende Ausgaben nachholen. |

## Als Nächstes

**Für 0.3.0 geplant** · Kompatible OBS-Aufnahmen mit einer ausgewählten Tonspur oder stumm direkt als MP4 übernehmen. Statische AVIF-Einzelbilder öffnen und im Stapel verarbeiten. Beim verlustbehafteten AVIF-Export eine feste Bytegrenze einhalten.

[OBS-Tonspur auswählen](docs/galerie.md#tonspur-einer-obs-aufnahme-wählen) · [AVIF-Bilder öffnen](docs/galerie.md#avif-bilder-öffnen) · [Dateigröße begrenzen](docs/galerie.md#dateigröße-begrenzen)

## Danach

| Bereich | Mögliche Verbesserungen |
| --- | --- |
| **Fotos und Grafiken** | Für Fotos, Bildschirmaufnahmen und Grafiken passende JPEG- und PNG-Einstellungen vergleichen. So kannst du bei einem Foto Platz sparen und bei einer Grafik kleine farbige Schrift schützen. |
| **Qualitätsprüfung** | Wichtige Stellen einmal markieren und über mehrere Ausgabegrößen hinweg prüfen. Eine Detailansicht soll zeigen, ob ein Rand beim Verkleinern oder erst beim Komprimieren auffällig wurde. |
| **Video** | Weitere Aufnahmen in AV1 und HEVC öffnen, AV1 als Ausgabe wählen und geeignete Grafikhardware für schnellere Exporte nutzen. Die verfügbaren Optionen hängen von deinem Gerät ab. |
| **Audio** | Tonspuren einzeln aus einer Aufnahme speichern, Lautheit und Spitzenpegel prüfen und die Lautstärke auf Wunsch angleichen. |

## Später

### Passende Einstellungen automatisch finden

Du legst fest, welche Formate erlaubt sind, was erhalten bleiben muss und wie groß die Datei sein darf. FX soll passende Varianten testen und die Auswahl begründen. Wenn keine Variante alle Vorgaben erfüllt, sollst du sehen, woran es liegt.

### Mehrere Ergebnisse aus einer Quelle

Ein einziger Auftrag soll aus derselben OBS-Aufnahme ein Video mit Spielton, die Mikrofonspur als Audiodatei und eine stumme Videofassung erzeugen können. Vor dem Start sollst du jede Spur und jeden Zielpfad prüfen können.

### Ein Größenlimit für das gesamte Paket

Wenn dein Upload insgesamt 25 MB umfassen darf, sollen Video, Bilder und Ton ein gemeinsames Größenlimit bekommen. Du bestimmst, welche Dateien unverändert bleiben müssen. Bei einem ZIP soll die Größe des fertigen Archivs zählen.

## Weitere Ideen

Diese Möglichkeiten werden geprüft. Ihre Reihenfolge ist offen.

- Überwachte Ordner und ein Schnellzugriff im Windows-Explorer für wiederkehrende Aufgaben
- Bildrezepte mit Spiegelung, Hintergrundfarbe, per Klick gewähltem Motivpunkt und Wasserzeichen
- Mehr Optionen für animierte Bilder, JPEG XL, Videoschnitt und Untertitel
- Vor einem erneuten Export prüfen, welche Dateien sich durch neue Kompressionseinstellungen verändern würden
- Bilder für Webseiten in mehreren Größen mit passenden HTML-Beispielen ausgeben

## Was bleibt

Die Verarbeitung bleibt lokal. Bei Bildern bleibt verlustfreie Kompression die Voreinstellung. Änderungen an Bildmaßen, Qualität oder Tonspuren sollen für dich vor dem Export nachvollziehbar sein.

[Eine Idee oder einen Anwendungsfall vorschlagen](https://github.com/fxde84/FX-Compress-and-Convert/issues) · [Zum Handbuch](docs/handbuch.md)
