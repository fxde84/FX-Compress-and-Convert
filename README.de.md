# FX Compress & Convert

[English](README.md) · **Deutsch** · [Bildergalerie](docs/galerie.md) · [Handbuch](docs/handbuch.md) · [Roadmap](ROADMAP.md)

Verkleinere einen ganzen Bilderordner, wähle für eine OBS-Aufnahme die passende Tonspur oder wandle eine WAV-Aufnahme in eine kleinere MP3-Datei um. FX Compress & Convert verarbeitet die Dateien lokal auf deinem Windows-PC. Für den Update-Hinweis fragt die App GitHub ab.

**[Für Windows x64 herunterladen](https://github.com/fxde84/FX-Compress-and-Convert/releases/tag/v0.2.0)** · Stabile Version **0.2.0** · [Installationsanleitung](https://github.com/fxde84/FX-Compress-and-Convert/blob/v0.2.0/docs/handbuch.md) · [Projektwebsite](https://fxde84.wtf/tools/compression-tool)

[![Original und Ausgabe bei gleicher Vergrößerung vergleichen](docs/screenshots/vergleich-dunkel-de.png)](docs/galerie.md#bilder-vergleichen)

*Die [Bildergalerie](docs/galerie.md) zeigt die für 0.3.0 vorgesehene Oberfläche. Der stabile Download ist 0.2.0.*

## Windows-Download wählen

| Ausgabe | So startest du die App | Prüfsumme |
| --- | --- | --- |
| [Setup](https://github.com/fxde84/FX-Compress-and-Convert/releases/download/v0.2.0/FX-Compress-Convert-0.2.0-Windows-x64-Setup.exe) | Installiere die App für dein Windows-Konto und öffne sie im Startmenü. | [SHA-256](https://github.com/fxde84/FX-Compress-and-Convert/releases/download/v0.2.0/FX-Compress-Convert-0.2.0-Windows-x64-Setup.exe.sha256) |
| [Portables ZIP](https://github.com/fxde84/FX-Compress-and-Convert/releases/download/v0.2.0/FX-Compress-Convert-0.2.0-Windows-x64-portabel.zip) | Entpacke das gesamte Archiv in einen beschreibbaren Ordner und öffne `compression-desktop.exe`. Zum Mitnehmen beendest du die App und kopierst den ganzen Ordner einschließlich `Daten`. | [SHA-256](https://github.com/fxde84/FX-Compress-and-Convert/releases/download/v0.2.0/FX-Compress-Convert-0.2.0-Windows-x64-portabel.zip.sha256) |

Beide Ausgaben enthalten FFmpeg und FFprobe und verwenden die Microsoft Edge WebView2 Runtime. Falls sie fehlt, führt der Starthinweis zur Downloadseite von Microsoft. Um eine Datei in PowerShell zu prüfen, setze bei `Get-FileHash -Algorithm SHA256 .\Dateiname` den tatsächlichen Dateinamen ein und vergleiche das Ergebnis mit der passenden Prüfsumme.

## Dein erster Export

1. Ziehe Dateien ins Fenster. Für einen Bildstapel kannst du auch einen Ordner oder ein ZIP öffnen.
2. Wähle ein Format oder Rezept und einen neuen Zielordner. Mit **In WebP umwandeln · Auflösung behalten** konvertierst du zum Beispiel mehrere Grafiken in ihrer ursprünglichen Größe.
3. Klicke auf **Vorschau erstellen** und öffne die **Bildvorschau**, um eine Ausgabe mit dem Original zu vergleichen. Mit **Export starten** speicherst du den Stapel. Prüfe anschließend das Ergebnis je Datei.

| Aufgabe | Einstieg |
| --- | --- |
| Ein quadratisches Vorschaubild und ein breites Banner aus einem Foto erstellen | [Bildrezepte und Zuschnitt](docs/handbuch.md#fotos-drehen-und-zuschneiden) |
| Das Gesamtbild einer PSD als WebP speichern oder einen ganzen Stapel prüfen | [Photoshop-Export](docs/handbuch.md#photoshop-datei-als-webp-exportieren) · [Prüfbogen](docs/galerie.md#stapel-prüfen) |
| OBS-Aufnahmen als MP4 oder WebM mit einem Uploadlimit je Clip ausgeben | [Videoanleitung](docs/handbuch.md#eine-obs-aufnahme-als-mp4-oder-webm-exportieren) |
| Eine Aufnahme in FLAC, MP3, M4A, Opus oder WAV umwandeln | [Audioanleitung](docs/handbuch.md#audiodateien-umwandeln-oder-verkleinern) |
| Metadaten bearbeiten und in einer eigenen Kopie speichern | [Metadaten](docs/handbuch.md#metadaten-bearbeiten) |

## Vorschau auf 0.3.0

- **[OBS-Spuren übernehmen](docs/galerie.md#tonspur-einer-obs-aufnahme-wählen)** aus einer kompatiblen H.264-MP4 mit einer AAC-Spur oder ohne Ton. Falls die Kopie das Limit überschreitet, kannst du eine Neukodierung erlauben.
- **[Statische AVIF-Bilder öffnen](docs/galerie.md#avif-bilder-öffnen)**, einzeln, aus einem Ordner oder ZIP. Prüfe die Vorschau und welche Metadaten das Rezept übernimmt.
- **[Eine Bytegrenze für AVIF festlegen](docs/galerie.md#dateigröße-begrenzen)** für verlustbehaftete Ausgaben. Passt keine getestete Qualitätsstufe, überspringt die App diese Variante und nennt die kleinste gemessene Größe.

## Automatisierung und Entwicklung

Die separaten Werkzeuge für Windows und Linux verwenden denselben Verarbeitungskern. Nutze die [Kommandozeile](docs/cli.md) für Skripte oder verbinde einen [lokalen MCP-Server](docs/mcp.md) mit den von dir freigegebenen Ordnern. Die oben verlinkten stabilen Windows-Downloads enthalten die Desktop-App.

[App bauen](docs/handbuch.md#windows-app-bauen-und-prüfen) · [Lokal testen](docs/handbuch.md#lokal-testen) · [Beispielrezepte](examples/) · [Funktionskatalog](docs/funktionskatalog.md) · [Problem melden](https://github.com/fxde84/FX-Compress-and-Convert/issues)

## Lizenz

Der Quellcode steht unter der [MIT-Lizenz](LICENSE). Im Ordner `licenses` der Windows-Pakete findest du die Lizenzhinweise zu FFmpeg, FFprobe und den mitgelieferten Codecs.
