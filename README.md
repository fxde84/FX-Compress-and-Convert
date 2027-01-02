# FX Compress & Convert

**English** · [Deutsch](README.de.md) · [Screenshots](docs/en/gallery.md) · [Guides](docs/en/README.md) · [Roadmap](docs/en/roadmap.md)

Compress images in batches, pick the audio track for an OBS clip or turn a WAV recording into a smaller MP3. FX Compress & Convert processes your files locally on Windows. The app contacts GitHub to check for updates.

**[Download for Windows x64](https://github.com/fxde84/FX-Compress-and-Convert/releases/tag/v0.2.0)** · Stable version **0.2.0** · [Installation guide](https://github.com/fxde84/FX-Compress-and-Convert/blob/v0.2.0/docs/en/handbook.md) · [Project website](https://fxde84.wtf/en/tools/compression-tool)

[![Compare the original and the exported image at the same zoom level](docs/screenshots/vergleich-dunkel-en.png)](docs/en/gallery.md#compare-images)

*The [screenshot gallery](docs/en/gallery.md) shows the interface planned for 0.3.0. The stable download is 0.2.0.*

## Choose a Windows download

| Edition | How to start | Checksum |
| --- | --- | --- |
| [Setup](https://github.com/fxde84/FX-Compress-and-Convert/releases/download/v0.2.0/FX-Compress-Convert-0.2.0-Windows-x64-Setup.exe) | Run the installer for your Windows account and open the app from the Start menu. | [SHA-256](https://github.com/fxde84/FX-Compress-and-Convert/releases/download/v0.2.0/FX-Compress-Convert-0.2.0-Windows-x64-Setup.exe.sha256) |
| [Portable ZIP](https://github.com/fxde84/FX-Compress-and-Convert/releases/download/v0.2.0/FX-Compress-Convert-0.2.0-Windows-x64-portabel.zip) | Extract the entire archive to a writable folder and open `compression-desktop.exe`. To move it, close the app and copy the whole folder, including `Daten`. | [SHA-256](https://github.com/fxde84/FX-Compress-and-Convert/releases/download/v0.2.0/FX-Compress-Convert-0.2.0-Windows-x64-portabel.zip.sha256) |

Both editions include FFmpeg and FFprobe and use the Microsoft Edge WebView2 Runtime. If it is missing, the startup prompt links to Microsoft’s download page. To verify a file in PowerShell, run `Get-FileHash -Algorithm SHA256 .\filename` with the actual file name and compare the result with its checksum.

## Your first export

1. Drag files into the app. For an image batch you can also open a folder or ZIP.
2. Choose a format or recipe and a new destination folder. For example, choose **Convert to WebP · Keep dimensions** to convert several graphics at their original size.
3. Choose **Create preview** and open **Image preview** to compare an output with the original. Select **Start export** to save the batch. Check the result for each file.

| Task | Where to start |
| --- | --- |
| Create a square thumbnail and a wide banner from one photo | [Image recipes and cropping](docs/en/handbook.md#rotate-and-crop-photos) |
| Convert a PSD composite to WebP or review a whole batch | [Photoshop export](docs/en/handbook.md#photoshop-psd-to-webp) · [Proof sheet](docs/en/gallery.md#review-a-batch) |
| Export OBS recordings as MP4 or WebM with an upload limit per clip | [Video guide](docs/en/handbook.md#obs-video) |
| Convert a recording to FLAC, MP3, M4A, Opus or WAV | [Audio guide](docs/en/handbook.md#audio) |
| Change tags and save a separate copy | [Metadata](docs/en/handbook.md#edit-metadata) |

## Preview of 0.3.0

- **[Copy OBS streams](docs/en/gallery.md#choose-an-obs-track)** from a compatible H.264 MP4 with one AAC track or no audio. You can allow re-encoding if the copy exceeds your limit.
- **[Open still AVIF images](docs/en/gallery.md#open-avif-images)** as files, folders or ZIP archives. Inspect the preview and check how the recipe handles metadata.
- **[Set an AVIF byte limit](docs/en/gallery.md#limit-the-output-size)** for lossy output. If no tested quality fits, the app skips that variant and reports the smallest size it measured.

## Automation and development

The separate Windows and Linux tools use the same processing engine. Use the [command line](docs/en/cli.md) for scripts or connect a [local MCP server](docs/en/mcp.md) with access to the folders you choose. The stable Windows downloads above contain the desktop app.

[Build and test](docs/en/handbook.md#build-and-test) · [Example recipes](examples/) · [Feature and technical notes](docs/en/technical-notes.md) · [Report a problem](https://github.com/fxde84/FX-Compress-and-Convert/issues)

## License

The source code is [MIT-licensed](LICENSE). The `licenses` folder in the Windows packages includes third-party notices for FFmpeg, FFprobe and the bundled codecs.
