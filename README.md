# FX Compress & Convert

**English** · [Deutsch](README.de.md)

Compress and convert images, audio, and video files locally on Windows. Export Photoshop graphics as WebP, convert a voice recording to lossless FLAC, or prepare an OBS recording with your preferred audio track and a 25 MB upload limit.

**[Download for Windows](https://github.com/fxde84/FX-Compress-and-Convert/releases/latest)** · [Windows guide](docs/en/handbook.md) · [English documentation](docs/en/README.md) · **[Roadmap](docs/en/roadmap.md)**

**For version 0.2.0** · [Rotate and crop](docs/en/handbook.md#rotate-and-crop-photos), [metadata](docs/en/handbook.md#edit-metadata), [WebP comparison](docs/en/handbook.md#compare-lossless-webp-settings) and [large MCP image jobs](docs/en/mcp.md#large-image-jobs). Check the [release notes](https://github.com/fxde84/FX-Compress-and-Convert/releases/latest) for the current Windows download.

![English image preview comparing the original PNG and a lossless WebP variant](docs/screenshots/vergleich-dunkel-en.png)

## What can you export?

| Tab | What you can do | Screenshots |
| --- | --- | --- |
| **Images** | Optimize a PNG at its original dimensions, export the composite stored in a Photoshop PSD as WebP, or create multiple sizes from one image. Preview original and output side by side. | [View screenshot](docs/screenshots/vergleich-dunkel-en.png) |
| **Video** | Export compatible H.264 OBS recordings in MP4 or MKV format as MP4 or WebM, individually or in a batch. Choose an audio track and an upload limit for each recording. | [View screenshot](docs/screenshots/videoexport-dunkel-en.png) |
| **Audio** | Save a 16-bit PCM WAV recording as lossless FLAC. Choose MP3, M4A (AAC), or Opus for smaller files, or uncompressed WAV for editing. | [View screenshot](docs/screenshots/audioexport-dunkel-en.png) |

Select files on the left, choose settings and a destination in the middle, and preview or export on the right. Each tab keeps its own selection and settings.

## Get started on Windows

- **Install for your Windows account.** Download the file ending in `Windows-x64-Setup.exe` and follow the setup wizard. Find the app in the Start menu. Windows **Settings → Apps** provides uninstallation. Your preferences and exported files stay available.
- **Run from a folder or USB drive.** Download the file ending in `Windows-x64-portabel.zip`, extract the entire archive to a writable folder and open `compression-desktop.exe`. To move it, close the app and copy the whole folder, including its `Daten` directory with preferences and logs.

Both downloads include FFmpeg and FFprobe. The app uses the **Microsoft Edge WebView2 Runtime**. If it is missing, the startup prompt links to Microsoft's download page.

Open **Language** to switch between **System**, **Deutsch**, and **English**. Open **Appearance** to choose **System**, **Light**, or **Dark**. The language changes immediately, including while an export is running. When GitHub has a newer stable release, the app offers its download page.

## Guides and development

- [Windows guide](docs/en/handbook.md) – create recipes, compare previews, and run batch exports.
- [Windows and Linux command line](docs/en/cli.md) – run jobs in scripts and read reports.
- [Local MCP server](docs/en/mcp.md) – automate media processing with access to the folders you choose.
- [Build and test](docs/en/handbook.md#build-and-test) – build the app and run the relevant checks locally.

## License

The project's source code is [MIT-licensed](LICENSE). Windows packages ship third-party notices, including the FFmpeg and FFprobe notices, in the `licenses` folder.
