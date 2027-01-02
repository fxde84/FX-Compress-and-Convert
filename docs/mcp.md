# Medien mit dem lokalen MCP-Server verarbeiten

**Deutsch** · [English](en/mcp.md)

Mit `compression-mcp` kann ein MCP-Client Bilder, Audio und Videos auf deinem Windows- oder Linux-Rechner verarbeiten. MCP steht für *Model Context Protocol*. Der Client startet das Programm und kommuniziert über die Standardein- und -ausgabe (STDIO). Du legst fest, aus welchem Ordner der Server lesen und in welchen er schreiben darf. Der Client erhält unter anderem Pfade, Bildmaße, Prüfsummen und Exportberichte.

**Entwicklungsstand für 0.3.0** · Die hier beschriebenen neuen OBS- und AVIF-Funktionen sind für 0.3.0 vorgesehen. Der stabile Download ist [0.2.0](https://github.com/fxde84/FX-Compress-and-Convert/releases/tag/v0.2.0).

Prüfe zuerst über `tools/list`, welche Werkzeuge dein Server unterstützt. Ältere Builds können andere Antworten liefern. [Stabile Veröffentlichungen](https://github.com/fxde84/FX-Compress-and-Convert/releases/latest)

Wenn du ein Werkzeugpaket zu einer Vorabversion testest, starte nach dem Austausch eine neue Sitzung. Vergleiche `serverInfo.version` in der Antwort auf `initialize` oder `server.version` aus `get_capabilities({})` mit der vollständigen Versionsnummer des Pakets. Bei einer Abweichung prüfe den Programmpfad im Client.

Beginne mit der [Einrichtung](#einmalige-einrichtung). Für [große Bildaufträge](#große-bildaufträge) kannst du die Planung im Hintergrund starten. Einen Beispielauftrag für Bilder findest du im [Katalogtest](#erster-katalogtest-mit-vier-mastern). Für [Audio](#audiodateien-exportieren) und [Video](#mp4-oder-webm-aus-einer-obs-aufnahme-erzeugen) gibt es eigene Werkzeuge.

**Linux x64.** Dasselbe CLI/MCP-Paket wurde unter Ubuntu 24.04 und 26.04 getestet. Für Audio und Video müssen `ffmpeg` und `ffprobe` im Suchpfad des Servers liegen. Falls ein älteres Entwicklungspaket unter Ubuntu 24.04 beim Start `GLIBC_2.43` meldet, verwende ein für Ubuntu 24.04 geprüftes Paket.

## Einmalige Einrichtung

1. Entpacke das Artefakt `compression-tool-Windows-x64` oder `compression-tool-Linux-x64` eines erfolgreichen manuellen Builds. Im Stamm liegen `compression-mcp` und `compression-tool` (Windows mit `.exe`) sowie `LICENSE`. Dazu kommen `licenses/`, `tools/install_mcp.py`, `docs/mcp.md`, `docs/en/mcp.md` und Beispielrezepte unter `examples/`. Unter Linux im entpackten Ordner `chmod +x compression-mcp compression-tool` ausführen. Beim Eigenbau mit `cargo build --release --locked -p compression-mcp -p compression-tool` liegen die Programme standardmäßig unter `target/release/`.
2. Lege zwei Testordner an, etwa `D:/Icon-MCP-Test/Quelle` und `D:/Icon-MCP-Test/Lieferungen`. Für den optionalen Katalogtest kopierst du vier eigene 512 × 512 Pixel große RGBA-PNGs nach `Quelle/Master`, je zwei Farbvarianten von zwei Motiven. Behalte Kategorien und Dateinamen bei, etwa `Quelle/Master/livestreaming/mikrofon__lavendel.png`.
3. Richte im MCP-Client einen lokalen STDIO-Server ein. Gib den Programmpfad und die Startargumente wie im folgenden Beispiel an. Passe die drei Pfade an deine Ordner an. Falls dein Client eine Argumentliste anbietet, trage Optionen und Pfade einzeln ein. Unter Linux verwendest du absolute Pfade und den Programmnamen `compression-mcp` ohne `.exe`.

```text
D:/Werkzeuge/FX-Compress-Convert/compression-mcp.exe --source-root D:/Icon-MCP-Test/Quelle --output-root D:/Icon-MCP-Test/Lieferungen
```

Prüfe in einer neuen Sitzung mit `get_capabilities({})` unter `server` Programmpfad, Version und SHA-256 sowie die beiden Freigaben `source_root` und `output_root`. Rufe `check_access({})` auf. Bei Erfolg sind `source_readable` und `output_writable` wahr. Die Schreibprobe verwendet temporäre Objekte. Auch beim Export werden die Freigaben geprüft. Gib Quell- und Zielpfade relativ zur jeweiligen Freigabe an. Beide Stammordner müssen existieren. Ersetze während eines Laufs keine Ordner durch Links oder Junctions.

### Fester Programmpfad und Updates

Du kannst den Server direkt starten oder ihn mit Python ab 3.11 an einem festen Ort installieren. Beende ihn vor einem Update. Verwende im entpackten Paket den Befehl für dein System. Beim Eigenbau im Projektordner setze vor den Dateinamen zusätzlich `target/release/`.

```powershell
python tools/install_mcp.py --binary .\compression-mcp.exe
```

```sh
python3 tools/install_mcp.py --binary ./compression-mcp
```

Standardziele sind `%LOCALAPPDATA%\FX Compress Convert\MCP\compression-mcp.exe` und `~/.local/bin/compression-mcp`. Mit `--directory` wählst du einen anderen Ordner. Optional prüft `--sha256` die Binärdatei gegen den erwarteten SHA-256-Wert. Bei einer Abweichung bleibt die vorhandene Installation erhalten. Der Helfer lädt nichts herunter.

Trage im Client den festen Programmpfad ein und behalte die Ordnerargumente bei. Nach einer Aktualisierung kannst du mit `python tools/install_mcp.py --rollback` (Linux `python3`) die letzte ersetzte Datei aus `.previous` wiederherstellen. Bei eigener Ablage denselben Wert für `--directory` verwenden. Starte die Verbindung neu und prüfe Identität und Zugriff erneut. Ältere Stände unterstützen eventuell keine Wiederaufnahme.

### Windows-Freigaben nach einem Pfadwechsel prüfen

1. Prüfe den Programmpfad sowie die Werte für `--source-root` und `--output-root`. Starte den Server nach einer Änderung neu und vergleiche die Angaben in `get_capabilities` mit der Konfiguration.
2. Zum Lesetest `check_images` für eine bekannte Datei mit `{"root":"source","files":["Master/Probe.png"]}` aufrufen. Die gemeldete SHA-256 lässt sich in PowerShell mit `Get-FileHash -LiteralPath 'D:/Icon-MCP-Test/Quelle/Master/Probe.png'` vergleichen.
3. Für einen Schreibtest einen eigenen temporären Lieferordner freigeben. Eine Bildkopie mit `plan_job` für einen neuen Unterordner planen, `run_job` ausführen und nach Abschluss `get_report` abrufen. Eine verifizierte Ausgabe und die passende Prüfsumme über `check_images` mit `root: "output"` bestätigen den Schreib- und Lesezugriff an diesem Ziel. Ein erfolgreicher Plan allein prüft die Schreibrechte noch nicht.

Scheitert bereits die Verbindung, enthält die Standardfehlerausgabe des Servers das betroffene Argument, den Ordnerpfad und die Ursache. Bei **„Vollständigen Ordnerpfad auflösen … Zugriff verweigert (os error 5)“** konnte der MCP-Prozess die Freigabe nicht kanonisch auflösen. Das kann in einer Windows-Sandbox auch dann passieren, wenn dieselbe Bilddatei über ihren bekannten Pfad lesbar ist. Für diesen Ordner den erlaubten Dateizugriff des Clients und die Windows-Ordnerrechte prüfen. Die Quelle benötigt Lesezugriff, der Zielordner benötigt für den Export zusätzlich Rechte zum Anlegen von Unterordnern und Dateien. Tritt die Zugriffsverweigerung erst beim Export auf, stehen Zielpfad und Dateifehler in der betroffenen Ausgabe von `get_report`.

## Große Bildaufträge

Lege für dieses Beispiel statische RGB- oder RGBA-PNGs mit 8 Bit je Kanal in `Master` ab. Verwende einen freien Zielordner. Lass für diesen verlustfreien Vergleich `quality`, `max_bytes` und `min_quality` weg. `webp_selection.saved_vs_thorough_bytes` im Bericht misst die zusätzliche Ersparnis gegenüber „Gründlich“. Sichere die vollständigen Argumente für eine spätere Wiederaufnahme. Übergib dieses Objekt an `plan_job`.

```json
{
  "input": "Master",
  "output": "Web",
  "background": true,
  "recipe": {
    "schema_version": 1,
    "outputs": [{"format": "webp", "preset": "webp_max_lossless"}]
  }
}
```

1. Bei `background: true` erhältst du eine `planning_id`. Frage in derselben Sitzung `get_plan_status({"planning_id":"…"})` ab, solange `status` auf `planning` steht. Hole das Ergebnis ab, bevor du die nächste Hintergrundplanung startest. Ohne diese Option wartet der Aufruf auf den Plan.
2. Prüfe bei `ready` die `plan_id`, Warnungen, Konflikte und Zähler. Bei `mode: "full"` steht der vollständige Plan unter `plan`. Bei mehr als 100 Zeilen oder mehr als 128 KiB nativem Plan-JSON liefert `summary` eine Übersicht. Dann fehlt `plan.inputs`. Ältere Clients ohne Seitenabruf müssen kleinere Aufträge planen. Bei `blocked` Fehlerseiten lesen und neu planen. Ein gesperrter Plan kann nicht starten.
3. Lies vor dem Start mit `get_plan_page({"plan_id":"…","offset":0,"limit":50})` die `rows`. Verwende jeweils `next_offset`, bis der Wert `null` ist. Zuerst kommen `output`-Zeilen mit `input_index` und `output_index` ab 0, danach ausgelassene Varianten als `omitted`. Standard sind 50, zulässig 1 bis 100 Zeilen und höchstens 128 KiB für das JSON-Array. Die vollständige MCP-Nachricht kann größer sein. Ist eine Zeile zu groß, behebe die Ursache vor dem Export.
4. Übergib die geprüfte `plan_id` an `run_job`. Bewahre die zurückgegebene `job_id` auf. Mit `get_job_status` verfolgst du den Lauf. Mit `cancel_job` kannst du ihn in derselben Sitzung abbrechen. Prüfe danach den [Bericht](#große-abschlussberichte-abrufen).

### Bildauftrag fortsetzen

Wähle schon beim ersten Export eindeutige, wiederholbare Namen, etwa `{name}_{width}` für Varianten mit unterschiedlichen Breiten. Mit `{time}` oder `{date}` können sich die Zielpfade bei einer neuen Planung ändern.

Nach einem Neustart mit **denselben beiden Freigaben** zeigt `list_jobs({})` die gespeicherten Bildaufträge, neueste zuerst. Mit ihrer `job_id` kannst du Status und gespeicherte Berichte erneut abrufen. Eine `planning_id` oder `plan_id` gilt nur in der ursprünglichen Sitzung. Bei einem regulären Abbruch gibt es einen Abbruchbericht. Nach einem Prozessabbruch kann der Status `interrupted` lauten und der Bericht fehlen. Erst der neue Plan prüft die vorhandenen Dateien.

1. Wiederhole `plan_job` mit dem ursprünglichen Auftrag und ergänze auf der obersten Ebene `"resume_job_id": "job-…"`. Verwende immer die jüngste Auftrags-ID dieser Kette.
2. Prüfe `resume.reused`, `resume.pending` und die neuen Planseiten. Nachgewiesene, übereinstimmende Dateien bleiben unverändert. Fehlende Ausgaben werden nachgeholt. Veränderte Quellen, andere Rezepte, veränderte Ziele oder belegte Pfade ohne Nachweis blockieren die Wiederaufnahme. Kläre den Konflikt oder plane einen neuen Auftrag mit leerem Ziel.
3. Starte ausdrücklich mit der **neuen** `plan_id` und speichere die neue `job_id`. Übernommene Ergebnisse tragen den Status `reused`.

Bewahre `.bildkompression-auftraege` und `.bildkompression-berichte` in der Ausgabefreigabe geschützt auf und lasse sie bei der Weitergabe der Bilder weg. Die Wiederaufnahme gilt für reguläre MCP-Bildexporte einschließlich `delivery_mode: "record"`. Ältere Aufträge ohne Nachweise, Reparaturpläne, Audio und Video sind davon ausgenommen.

## Audiodateien exportieren

Mit `inspect_audio` und `{"source":"Aufnahmen/Intro.wav"}` erhältst du Codec, Kanalzahl, Abtastrate, Dauer und Dateigröße. `get_capabilities` zeigt die verfügbaren Audioencoder unter `core.audio.profiles`.

Rufe `plan_audio` beispielsweise mit `{"source":"Aufnahmen/Intro.wav","destination":"Web/Intro.mp3","bitrate_kbps":96}` auf. Die Pfade beziehen sich auf die konfigurierte Quell- bzw. Ausgabefreigabe. Für WAV und FLAC entfällt die Bitrate. Prüfe den Zielpfad und übergib die erhaltene `plan_id` an `run_job`. Nutze die `job_id` für `get_job_status`, `cancel_job` und `get_report`. Der Bericht enthält `kind: "audio_export"` sowie die tatsächlichen Dateigrößen einer geschriebenen Ausgabe. [Unterstützte Formate](https://github.com/fxde84/FX-Compress-and-Convert/blob/main/docs/cli.md#audiodateien-umwandeln)

## MP4 oder WebM aus einer OBS-Aufnahme erzeugen

Der Server verwendet dieselben lokalen Videowerkzeuge wie die CLI. `get_capabilities` meldet unter `core.video.profiles` die Verfügbarkeit von `mp4_h264_aac` und `webm_vp9_opus` auf dem Server. Die Sitzung verwendet die konfigurierten Quell- und Zielordner.

1. Rufe `inspect_video` mit `{"source":"Aufnahmen/Stream.mkv"}` auf. Lies bei mehreren OBS-Tonspuren den absoluten `index` der gewünschten Spur aus `audio_tracks`.
2. Rufe `plan_video` mit `{"source":"Aufnahmen/Stream.mkv","destination":"Web/Clip.webm","audio_stream":2,"max_bytes":25000000}` auf. Das optionale `max_bytes` begrenzt die vollständige Ausgabedatei in Byte. Die Endung `.webm` wählt VP9 und Opus, `.mp4` wählt H.264 und AAC. Hat die Quelle nur eine Tonspur und ist diese AAC, wird sie automatisch gewählt. Bei einer stummen Quelle entfällt `audio_stream`.
3. Kontrolliere Quelle, Ziel und Tonspur im Plan. Starte `run_job` mit der erhaltenen `plan_id`. Für Status und Abbruch übergib die `job_id` an `get_job_status` bzw. `cancel_job`.
4. Hole den Abschlussbericht mit `get_report` und der `job_id`. `summary.kind` und `report.kind` nennen das Profil als `video_mp4` oder `video_webm`. `report.status` unterscheidet `written`, `skipped_existing`, `byte_limit_unmet` und `cancelled`. Bei `byte_limit_unmet` liefern auch der Auftragsstatus und die Berichtszusammenfassung das angeforderte `max_bytes` und die kleinste getestete Dateigröße `smallest_tested_bytes`. Die Sitzung speichert auch den vollständigen Videobericht mit Prüfsumme im Berichtsordner der Ausgabefreigabe.

Für die direkte Übernahme einer MP4 nutze `plan_video` mit `{"source":"Stream.mp4","destination":"Clip.mp4","mode":"copy_only","audio_stream":1}`. Für eine stumme Ausgabe ersetze `audio_stream` durch `no_audio: true`. `copy_if_possible` erlaubt bei MKV, fehlender Kopierunterstützung oder überschrittenem Limit die Neukodierung. Standard und WebM verwenden `reencode`. Prüfe `streams.video`, `streams.audio` und die gemessene Kopiergröße `copy_bytes` im Bericht.

### Mehrere Aufnahmen in einem Auftrag

Mit `plan_video_batch` legst du die Reihenfolge, das gemeinsame Format (`mp4` oder `webm`) und den Zielordner unter der Ausgabefreigabe fest. Ein Punkt als `output_root` verwendet direkt die Freigabe. `mode` gilt für den ganzen Stapel. Wähle je Aufnahme den absoluten Streamindex aus `inspect_video` oder setze `no_audio` auf `true`. Im Beispiel übernimmt nur die erste Ausgabe Ton. Jede Byteobergrenze gilt für die komplette jeweilige Ausgabe.

```json
{
  "output_root": "Web",
  "format": "mp4",
  "mode": "copy_only",
  "items": [
    {"source": "Runde 1.mp4", "audio_stream_index": 1, "max_bytes": 25000000},
    {"source": "Runde 2.mp4", "no_audio": true, "max_bytes": 10000000}
  ]
}
```

Prüfe in `plan.items` alle Ziele und mögliche Zeilenfehler. Starte den Stapel mit `run_job` und der `plan_id`. Unter `get_job_status` stehen die Anzahl der abgeschlossenen Aufnahmen und die Gesamtzahl. `cancel_job` stoppt den aktiven Export und die Warteschlange. Der Abschlussbericht meldet `completed`, `partial`, `failed` oder `cancelled`. Jede Zeile enthält einen Einzelbericht oder eine Fehlermeldung. Bei einem verfehlten Uploadlimit steht die kleinste getestete Größe unter `items[].report.smallest_tested_bytes`. Für große Stapel liefert `get_report` mit `view: "page"`, `offset` und `limit` die Zeilen in Auftragsreihenfolge.

## Erster Katalogtest mit vier Mastern

1. Prüfe mit `check_images`, ob die vier PNG-Dateien unter `Master` jeweils 512 × 512 Pixel und RGBA haben.
2. Übergib den Inhalt des [Vier-Größen-Rezepts](../examples/icon-katalog.json) im Feld `recipe` an `plan_job`. Verwende `Master` als `input` und `Erstlauf/Teststil` als `output`.
3. Prüfe die 16 Zielpfade. Starte den Export mit `run_job` und der erhaltenen `plan_id`. Rufe nach Abschluss den Bericht mit `get_report` ab und prüfe Maße, Transparenz und Pixelprüfsummen der Ausgaben.

Das Rezept erzeugt je Master `PNG-512`, `PNG-256`, `PNG-128` und `PNG-64` und übernimmt die darunterliegenden Kategorieordner. Die drei kleineren Bilder entstehen jeweils direkt aus dem 512er-Master. Für die 512er-Originalgröße vergleicht man Breite, Höhe und `rgba16_sha256` zwischen Quelle und Lieferung. Der Dateihash `sha256` darf sich bei der verlustfreien Optimierung ändern. Wenn der Auftrag bytegleiche Master vorschreibt, verwende das [Rezept mit bytegleicher Masterkopie](../examples/icon-katalog-original-und-kleingroessen.json). `get_capabilities` führt dafür `copy_original` unter `core.operations`. Der Bericht bestätigt den Dateihash jeder erfolgreich erstellten Kopie unter `output_sha256` und den zugehörigen Quellhash unter `plan.source_sha256`.

## Zweiter Katalogtest mit einer fehlenden 128er-Datei

1. Einen separaten Testbestand aus **15** geprüften Dateien vorbereiten und ihre relativen Pfade und SHA-256-Werte festhalten. Genau eine 128er-Datei eines Motivs und einer Farbe auslassen.
2. Das [128er-Rezept](../examples/icon-katalog-128.json) mit genau einem Eintrag in `files` planen, beispielsweise `["Master/livestreaming/mikrofon__lavendel.png"]`. Als `output` einen neuen Lieferordner wie `Nachtrag/Teststil/PNG-128/livestreaming` verwenden. Bei Einzeldateiauswahl gibt dieses Ziel die Kategorie vor. Der Plan muss genau einen Zielpfad ausweisen.
3. Nach dem Export die Lieferdatei mit `check_images` und `root: "output"` prüfen. Ordne die Ausgabe anhand von Motiv, Farbe und Größe zu. Beim anschließenden Kopieren in den **Testbestand** muss die neue Datei denselben Dateihash wie die Lieferung haben. Die 15 vorhandenen Pfade und Dateihashes müssen weiter übereinstimmen.

## Werkzeuge und Rückgaben

Die maschinenlesbaren Eingabeschemata liefert MCP `tools/list`. Erfolgreiche Werkzeugaufrufe geben JSON in `structuredContent` zurück. Bei `isError: true` den Fehler des Aufrufs auswerten. Ein laufender Auftrag kann unabhängig davon im Schlussbericht übersprungene oder fehlgeschlagene Einzeldateien enthalten.

| Werkzeug | Eingabe | Ergebnis |
|---|---|---|
| `get_capabilities` | `{}` | Identität des Servers, freigegebene Verzeichnisse, MCP-Funktionen und Bild-, Audio- und Video-Unterstützung unter `core`. |
| `check_access` | `{}` | Lesezugriff auf die Quelle und Schreibprobe im Ziel. |
| `check_images` | `files` mit relativen Dateipfaden, optional `root` als `source` oder `output` | Tatsächliche Dateigröße, SHA-256, Format, Maße, Farbtyp und Bittiefe. Bei PNG zusätzlich SHA-256 der dekodierten RGBA-Pixel als vier 16-Bit-Kanäle in Big-Endian-Reihenfolge. |
| `plan_job` | `recipe`, genau eines von `input` (Ordner oder ZIP) und `files` (Dateiliste), dazu `output`. Optional `threads`, `ram_mib`, `background`, `resume_job_id` und `delivery_mode` (`record` oder `check`). | Bildplan mit `plan_id`, `mode` und `workload` oder zunächst `planning_id`. Bei einer Lieferprüfung den Reparaturplan prüfen. |
| `get_plan_status` | `planning_id` | Fortschritt der Planung, fertiger Plan oder Fehler. |
| `get_plan_page` | `plan_id`, `offset` ab 0, optional `limit` | Planzeilen in `rows` und `next_offset`. |
| `list_jobs` | Optional `offset`, `limit` | Gespeicherte Bildaufträge in `jobs`, nächste Seite ab `next_offset`. |
| `get_delivery_page` | `plan_id` aus einer Lieferprüfung, `offset` (ab 0), optional `limit` (1 bis 100) | Weitere geprüfte Varianten unter `entries`. `next_offset` gibt den Start der nächsten Seite an. |
| `run_job` | `plan_id` | Startet den geprüften Auftrag im Hintergrund und liefert `job_id`. Erneutes Starten derselben Plan-ID liefert denselben Lauf. |
| `get_job_status` | `job_id` | Status und Fortschritt über `completed_outputs` und `total_outputs`. |
| `get_report` | `job_id`, optional `view`, `offset`, `limit` | Zusammenfassung und Verweis auf die vollständige JSON-Datei. Kleine Berichte stehen beim Standardabruf weiterhin auch unter `report`. Einzelzeilen lassen sich seitenweise abrufen. |
| `inspect_video` | `source` | Videoeigenschaften und absolute Indizes der Tonspuren. |
| `plan_video` | `source`, `destination`, optional `mode` und `max_bytes`. Für die Tonwahl entweder `audio_stream` oder `no_audio: true`. | MP4- oder WebM-Exportplan mit einer Ausgabe und einer `plan_id` für `run_job`. |
| `plan_video_batch` | `output_root`, `format`, `items`, optional `mode`. Je Eintrag `source`, optional `max_bytes`. Für die Tonwahl entweder `audio_stream_index` oder `no_audio: true`. | Videostapel mit Tonspur und optionalem Uploadlimit je Aufnahme planen. |
| `inspect_audio` | `source` | Audioeigenschaften und Größe der Quelldatei. |
| `plan_audio` | `source`, `destination`, optional `bitrate_kbps` | Audioexportplan mit einer Ausgabe und einer `plan_id` für `run_job`. |
| `cancel_job` | `job_id` | Fordert einen Abbruch an. Eine laufende Einzelverarbeitung kann noch fertig werden. Bereits geschriebene Dateien stehen im Bericht. |

`workload.total_outputs` zählt alle Ziele. `existing_outputs` zählt die zum Planungszeitpunkt belegten Ziele. Unter `pending_png` steht je Preset, wie viele freie Ziele eine PNG-Optimierung oder eine Skalierung nach PNG erfordern. Bei einer geplanten erweiterten PNG-Suche erläutert `hint` den höheren Aufwand. Für eine Laufzeitschätzung einige repräsentative Quellen mit denselben Größen und Presets in ein frisches Ziel exportieren und die gemessene Zeit pro Quelle auf den Stapel hochrechnen. [Messung an einem RGBA-Stapel](rgba-stapel.md)

Mit `"preset": "adaptive"` wählt eine PNG-Variante die adaptive verlustfreie Optimierung. `get_capabilities` führt sie in `core.png.lossless_search_presets`. Der Plan zählt die ausstehenden adaptiven Ausgaben unter `workload.pending_png.adaptive`. Farb- und Alphawerte bleiben bei der Kompression erhalten. [Adaptive PNG-Optimierung](https://github.com/fxde84/FX-Compress-and-Convert/blob/main/docs/cli.md#adaptive-png-optimierung)

Das [schnelle Kleingrößenrezept](../examples/icon-katalog-kleingroessen-schnell.json) verwendet `fast_rgba` und erzeugt 256, 128 und 64 Pixel jeweils direkt aus dem Master mit `smooth`. Für eine zusätzliche bytegleiche 512er-Ausgabe eine Variante `{"folder":"PNG-512","copy_original":true}` aufnehmen.

Für detailbetonte 64er gibt es ein [Rezept mit Lanczos 3](../examples/icon-katalog-lanczos-64.json). Die 128er und 256er verwenden darin weiterhin `smooth`. Vor dem Einsatz eines neuen Servers zeigt `get_capabilities` unter `core.resize.resampling` die verfügbaren Filter. Im Plan und im Schlussbericht steht die Wahl je Ausgabe unter `resize.settings.resampling` im jeweiligen Einzelplan. [Abgleich mit freigegebenen 64er-Referenzen](rgba-stapel.md#welcher-filter-passt-für-64-pixel)

Der Server bewahrt die Originale. Bei einem neuen Export werden bereits belegte reguläre Zieldateien übersprungen. Pro Serververbindung kann ein Export laufen. Im Arbeitsspeicher der Sitzung bleiben bis zu 32 Einträge mit ihren Berichten. Für einen weiteren Plan gibt sie den ältesten inaktiven Eintrag frei. Die gespeicherten Berichtsdateien stehen auch nach Sitzungsende zur Verfügung.

Für `check_images` werden PNG, JPEG, WebP, TIFF, HEIC, AVIF, GIF und PSD unterstützt. PSD-Quellen werden von `plan_job` als WebP in Dokumentauflösung oder einer gewählten Größe geplant. Die unterstützten PSD-Dateien und Grenzen sind in der [CLI-Anleitung](https://github.com/fxde84/FX-Compress-and-Convert/blob/main/docs/cli.md#photoshop-dateien-als-webp) beschrieben.

Die Pixelprüfsumme bei PNG berücksichtigt auch unsichtbares RGB und die unteren Bits von 16-Bit-Mastern. Sie beschreibt die gespeicherten Pixel vor Anwendung von ICC oder EXIF-Ausrichtung. Farbprofile und Orientierung sind eigene Bildeigenschaften.

## Große Abschlussberichte abrufen

Ob der verbundene Server die Funktion anbietet, zeigt `get_capabilities` unter `reports`. Sobald der Bildkern einen vollständigen Bericht liefert, schreibt ihn der Exportworker in die konfigurierte **Ausgabefreigabe**. Das gilt auch für Aufträge mit Teilfehlern oder einem bestätigten Abbruch. Der Server liest die geschriebenen Bytes zur SHA-256-Prüfung zurück und veröffentlicht die Datei unter `.bildkompression-berichte/<Job-ID>-<SHA-256>.json`. Ein vorhandener Dateiname wird geschützt. Die Datei enthält den nativen Bericht einschließlich der Quell- und Zielpfade.

1. Mit `get_job_status` auf den endgültigen Status warten. Schon diese Antwort enthält bei erfolgreicher Speicherung `report_file.path` (relativ zur Ausgabefreigabe), `report_file.bytes` und `report_file.sha256`. Zum Prüfen unter Windows `Get-FileHash -Algorithm SHA256 -LiteralPath '…'` auf die angegebene Datei anwenden.
2. Für die Zähler `get_report` mit `{"job_id":"…","view":"summary"}` aufrufen. Unter `summary` stehen Gesamtzahl, geschriebene, übersprungene, fehlgeschlagene und abgebrochene Ausgaben. Ohne `view` liefert der Standardabruf bei einem nativen Bericht bis 128 KiB zusätzlich `mode: "full"` und `report`, bei größeren Berichten `mode: "summary"`.
3. Für einzelne Ausgaben mit `{"job_id":"…","view":"page","offset":0,"limit":50}` beginnen. Die Zeilen stehen in `outputs`. Den zurückgegebenen `next_offset` für die nächste Seite verwenden, bis er `null` ist. Eine Seite enthält bis zu 100 Zeilen und höchstens 128 KiB natives JSON für das Zeilenarray. Die MCP-Verpackung kommt hinzu. Übersteigt eine einzelne Zeile dieses Budget, nennt der Toolfehler den Index und verweist bei erfolgreicher Speicherung auf die vollständige Datei.

Bei gespeicherten Bildaufträgen kannst du `get_report` nach dem Neustart mit derselben `job_id` und denselben Freigaben erneut aufrufen. Bei anderen Auftragsarten nach Sitzungsende die gespeicherte Datei öffnen. Meldet der Server `report_file_error`, lies den Bericht noch in der laufenden Sitzung und prüfe Speicherplatz und Schreibrechte. [Frühere Messung des Berichtsabrufs](mcp-bericht-comic-look.md)

## AVIF prüfen und umwandeln

Mit `check_images` und `{"files":["Foto.avif"]}` prüfst du das Format. Für `plan_job` kannst du eine AVIF-Datei, einen Ordner oder ein ZIP wählen. Unterstützt sind statische 8-Bit-SDR-Bilder mit sRGB oder passendem ICC-Profil. Bei AVIF-Ausgabe mit Limit ist `quality` von 0 bis 100 Pflicht. Auch 100 ist verlustbehaftet. Ohne Limit und Qualität bleibt AVIF verlustfrei.

```json
{
  "files": [
    "Foto.avif"
  ],
  "output": "Export",
  "recipe": {
    "schema_version": 1,
    "outputs": [
      {
        "format": "avif",
        "quality": 85,
        "min_quality": 35,
        "max_bytes": 8000
      }
    ]
  }
}
```

## Dateigrößenlimit im Stapelplan

Rezepte mit `outputs[].when` verwenden dieselben Bedingungen wie die Windows-App und die CLI. `plan_job` gibt die Gründe pro ausgelassener Variante im Vollplan unter `plan.omitted_variants` oder als `omitted` auf den Planseiten zurück. `workload.total_outputs` und der Fortschritt zählen die zur Ausführung vorgesehenen Varianten. Die Anzahl der bedingt entfallenen Varianten steht in `workload.omitted_variants` und nach dem Lauf in `summary.omitted_variants`. Die Gründe stehen auch im vollständigen Bericht. [Rezeptfelder und Beispiel](https://github.com/fxde84/FX-Compress-and-Convert/blob/main/docs/cli.md#bedingungen-pro-rezeptvariante)

Bei JPEG-, WebP- und AVIF-Ausgaben mit Größenlimit übergibt `plan_job` die Rezeptfelder `max_bytes`, optional `min_quality` und `quality`, an den gemeinsamen Bildkern. Bei AVIF ist `quality` ausdrücklich anzugeben. Prüfe jede Variante im Bericht, auch bei `completed`. `byte_limit.selected_quality` nennt die gewählte Qualität, `byte_limit.smallest_bytes` die kleinste gemessene Größe. Passt keine Stufe, steht dort `skipped` mit dem Grund `byte_limit_unmet`. Für diese Variante entsteht keine Datei. [Felder und Verhalten bei überschrittenem Limit](https://github.com/fxde84/FX-Compress-and-Convert/blob/main/docs/cli.md#verbindliche-dateigröße-je-jpeg--webp--oder-avif-ausgabe)

## Ressourcen im Stapelplan

Bei jedem neuen Stapel zeigt `plan.performance` das wirksame Threadlimit, das RAM-Budget in Bytes und die geschätzte Anzahl gleichzeitig verarbeiteter Eingaben. Die Schätzung pro Quelle steht im Vollplan unter `plan.inputs[].estimated_ram_bytes` und auf den Planseiten in den Ausgabezeilen unter `estimated_ram_bytes`. Beispielsweise begrenzen `"threads": 8` und `"ram_mib": 4096` als Argumente von `plan_job` diesen Auftrag. Ohne Angaben verwendet der Server die automatische Ermittlung und etwaige lokal gesetzte Umgebungsgrenzen. Die Grenzen des bestätigten Plans gelten beim späteren `run_job`. [Felder und Verhalten des Bildkerns](https://github.com/fxde84/FX-Compress-and-Convert/blob/main/docs/cli.md#parallelverarbeitung-und-ram-budget)

## Prüfung ohne Katalogdaten

Im Quellrepository verwenden die Integrationstests Python mit Pillow und PyPNG. Sie erzeugen eigene Testmotive und vergleichen die Ergebnisse von MCP und CLI. Alle Prüfdaten dafür liegen im temporären Verzeichnis des Tests.

```powershell
python tests/integration/icon_mcp.py target/release/compression-tool.exe target/release/compression-mcp.exe
python tests/integration/mcp_jobs.py target/release/compression-mcp.exe
python tests/integration/mcp_recovery.py target/release/compression-mcp.exe
```

Der offizielle MCP Inspector lässt sich mit `npx --yes @modelcontextprotocol/inspector@2.17.0` starten. Getestet mit Node.js 24.22.1. Im Browser **STDIO** wählen. Als **Command** den absoluten Programmpfad und als **Args** die beiden Ordnerargumente wie im [Einrichtungsbeispiel](#einmalige-einrichtung) eintragen. Unter **Tools** die Werkzeugliste laden und `get_capabilities` aufrufen. Zum Test einer einzelnen Datei in `plan_job` die folgenden Argumente verwenden und den Bildnamen an die Testquelle anpassen. [MCP Inspector](https://modelcontextprotocol.io/docs/tools/inspector)

```json
{
  "recipe": { "schema_version": 1, "outputs": [{}] },
  "files": ["Master/livestreaming/mikrofon__lavendel.png"],
  "output": "Inspector-Test"
}
```

In derselben Verbindung die zurückgegebene `plan_id` an `run_job` übergeben. Mit der erhaltenen `job_id` erst `get_job_status` und nach Abschluss `get_report` aufrufen.
