# Windows handbook

[Deutsch](../handbuch.md) · **English** · [All English guides](README.md) · [Screenshot gallery](gallery.md)

**Development build for 0.3.0** · The new OBS and AVIF features described here are planned for 0.3.0. The stable download is [0.2.0](https://github.com/fxde84/FX-Compress-and-Convert/releases/tag/v0.2.0).

## Install or run portable

Choose the x64 installer or portable ZIP on the [release page](https://github.com/fxde84/FX-Compress-and-Convert/releases/latest). Open the installer, choose English or German, and follow the wizard to add the app to the Start menu for your Windows account. For portable use, extract the entire ZIP into a writable folder and open `compression-desktop.exe`. Close it before moving the folder. The portable folder contains its own `Daten/WebView2` profile and `Daten/Logs`.

Both downloads include FFmpeg and FFprobe and use the Microsoft Edge WebView2 Runtime. If the runtime is missing, the startup message offers Microsoft's download page. To verify either download, run `Get-FileHash -Algorithm SHA256 <download-file>` in PowerShell and compare the hash with the matching `.sha256` file.

## Use the main window

Choose **Images**, **Video**, or **Audio**. Add sources on the left, choose settings and a destination in the middle, and preview or export on the right. Switching tabs preserves their selections and settings. **New job** clears the current tab. Drag files into the window or paste files copied in Explorer with **Ctrl+V** to open the matching tab. Focus an **i** button with Tab, open it with Enter, and close it with Esc.

**Language** offers **System**, **Deutsch**, and **English**. German variants of the Windows display language select German. Other Windows display languages select English. The app applies the language immediately and remembers your selection. **Appearance** offers **System**, **Light**, and **Dark**. System follows the Windows theme while the app runs.

At launch, the app checks GitHub for a newer stable release. **Open download** opens the official release page. **Later** dismisses the notice for that session. Exports run locally and work offline.

## Edit metadata

Choose **Metadata** to see files already loaded in **Images**, **Video**, and **Audio**. **Edit metadata** in the middle column of a media tab opens the same view filtered to that tab. Choose **All** to see every source, including files excluded from a recipe. Paths and ZIP member names distinguish files with identical names.

1. Select one file on the left. Search fields and values in the middle. Make changes under **Editable fields**. Technical details appear under **Read only**.
2. Edit a value or clear it to remove it. Image copyright can only be replaced. Compare **Before** with **New** on the right. Check the group and technical field name when labels repeat. **Remove** indicates a cleared field. Drafts are separate for each file and stay available during the session.
3. Use **Choose output file** to adjust the destination, then **Export copy** to write just that file in its original format. The default name adds `-meta` beside the source or ZIP. Existing files are never overwritten. The app reads back edited fields and reports values the format could not retain.
4. **Discard changes** affects the selected file. **New job** in **Metadata** clears metadata drafts. Source lists, recipes and reviewed plans in the other tabs remain intact. To change formats, use the exported copy as the source. Afterwards, check which tags the recipe and destination format preserved.

JPEG, static PNG and static WebP support selected EXIF text, existing descriptive XMP properties, image copyright and, for PNG, unambiguous text fields. Use XP fields for Unicode. Classic EXIF text fields such as `Artist` require ASCII. Other image types may be listed without editable fields. WAV, FLAC, MP3, M4A, Ogg, Opus, MP4 and MKV support format-specific tags such as title and artist. The app copies media without re-encoding and reads the edited fields back for verification. Clearing fields does not sanitize a file. Old values can remain in unused EXIF data.

## Images

1. Open individual images, select a folder, or open a ZIP. A folder or ZIP replaces the previous selection. Tick the files you want and use **Format** to narrow the list. **All formats** restores the full list and its existing checkmarks. Click a column heading to sort it.
2. Select a recipe. **Optimize file size · Keep dimensions** starts with **Same as source** and **Original dimensions**. **Convert to WebP · Keep dimensions** produces lossless WebP. **Optimize PNG size losslessly** tries pixel-identical PNG encodings. **Export each image as two PNGs** caps the short edge of one output and the long edge of the other at 1200 px, without upscaling.
3. Choose a destination or leave it blank for the default **Export** subfolder in the source folder or alongside a ZIP or the first selected file. A recipe can use the source folder directly instead.
4. Choose **Create preview** to check output names, paths, dimensions, and conflicts. The preview also lists variants omitted by source conditions.
5. Choose **Start export** to write the files. In a compact window, expand **Job size comparison** to see the totals. The comparison counts each source with a saved variant once and sums all saved outputs. It shows the resulting savings or increase. **Cancel** stops the job. The current encoding attempt may finish first. Previously saved outputs stay in place.

**Canceled** means processing was stopped. For **Skipped**, check the reason shown for that variant. For example, if no tested quality fits the size limit, no file is written. Other variants may still finish.

**If the preview blocks export.** One unsupported variant can block the whole job. Read the reason and check the file paths. If more than three outputs are blocked and the message points to the log, open it to see all cases. Deselect the affected file or change the recipe and create a new preview.

- PNG text fields, JPEG comments or additional images in HEIC files can prevent conversion or resizing. This can also affect a copy with newly added metadata.
- **Fully opaque** checks the pixels. An RGBA image can pass that test and still have an alpha channel. Choose PNG or WebP for these files. JPEG export does not accept an alpha channel.

### Open and compare AVIF images

[See how to select AVIF files and convert them to WebP.](gallery.md#open-avif-images)

Open still 8-bit SDR AVIF images in color or grayscale. The file needs sRGB color information or a matching ICC profile. Straight alpha is supported. The app applies rotation and mirroring from the container. You can open individual files, folders or ZIP archives, compare images and review them in the proof sheet. [Format limits](cli.md#convert-avif-images)

**Optimizing AVIF and HEIC.** The **Optimize file size · Keep dimensions** preset re-encodes the image losslessly. Check the notice next to the variant in the export preview. With the default settings it reads “The file may become larger. EXIF and XMP will be omitted.” For a custom recipe, the notice shows which of these tags are retained. Before replacing an original, export a sample to a separate folder and check its size and metadata. Enable **Skip outputs larger than the source file** to prevent larger files from being saved. For an unchanged copy, choose **Include a byte-identical copy of the original**.

### Compare lossless WebP settings

Try one representative graphic before spending extra time on an entire batch.

1. Open a PNG in **Images**. Set the variant's **Output format** to **WebP** in the recipe editor. With **Same as source**, you can select the comparison only when all matching selected images produce WebP, such as WebP files and supported PSDs. For a mixed folder, choose WebP explicitly.
2. Open **More variant options → Compression and resizing**. Under **Compression**, select **Maximum lossless**. FX tests two lossless settings and keeps the smaller verified file. **Thorough** wins a tie. Alternatively, use **Link a JSON file** with the [sample recipe](../../examples/webp-max-lossless.json).
3. Select **Create preview**, then **Image preview** for the variant. Wait for measurement to finish. The **WebP** line shows the extra savings over **Thorough**. The size change next to the variant compares it with your source.
4. Check the result after export. **WebP trial** marks a candidate discarded by the size rule. That file was not saved.

**Example** · In our test, the [164,598-byte PNG](../screenshots/bilder-dunkel.png) became a 79,392-byte WebP, saving 85,206 bytes from the source. **Thorough** alone produced 84,656 bytes. Comparing settings saved another 5,264 bytes. [Run the same example in the CLI](cli.md#compare-two-lossless-webp-settings)

**If the setting changes** · Lossy quality (even 100), a file size limit or another explicit output format resets compression to **Fast**. **Include a byte-identical copy of the original** suspends processing. Switch back to **Process image** to restore the previous settings.

**No additional savings** means that the second attempt saved zero bytes. **Same size · Thorough kept** indicates a tie. Without resizing or other image edits, FX can retain existing WebP image data, for example when the input is already lossy. After cropping or resizing, lossless encoding applies to the edited image.

### Photoshop PSD to WebP

Add a supported RGB PSD v1 with 8 bits per channel and a usable stored composite. **Same as source** exports that composite as WebP. The WebP recipe also works here and retains the image dimensions. Photoshop's **Maximize PSD and PSB File Compatibility** can write the composite when saving. The app uses that flattened image, including supported transparency and the embedded color profile.

### Preview, compare, and inspect batches

Click **Image preview** on a planned variant to generate a temporary candidate in memory. The dialog shows the source, candidate, measured file sizes, and any result from a quality search. **Estimate file size** measures up to three sources. It can project the result for comparable batches or display the measured sample. A large preview may show the original first while the output is generated.

After export, **Compare images** opens the saved variant alongside the original. Use **1:1** to inspect pixels and switch backgrounds to check transparent edges. The visual comparison supports static PNG, JPEG, WebP and AVIF, plus PSD composite to WebP.

[Compare PNG and WebP previews](gallery.md#compare-images) · [Review the entire batch](gallery.md#review-a-batch)

**Open proof sheet** shows twelve outputs per page at actual pixel size. Filters apply to all pages. Use them to view a specific recipe variant or find missing or omitted files. **Recheck files** refreshes their status. Select an output for an individual view or an original comparison.

### Edit recipes

Choose **New** to start a draft, **Open…** to edit a JSON recipe, or **Save as…** to save it. A linked JSON file is reread for each preview. The [examples](../../examples/) work with the desktop app and CLI.

- Each output variant has its own output format, dimensions, name, and subfolder. Expand or collapse it from its heading. A custom variant name identifies it in the UI and reports.
- Scale by width, height, percentage, short edge, long edge, or **Bounding box**. Proportional fitting can produce a smaller result than the box. Padding fills the empty space, cropping trims the excess, and stretching sets both dimensions independently. Enable upscaling when the image needs to grow.
- Under **More variant options**, customize filename tokens, encoding, and the per-variant size rule. `{name}_{width}` produces `logo_64.png` for a 64-pixel-wide export of `logo.png`. A blank variant pattern uses the recipe pattern.
- Under **Source image conditions**, set accepted formats, transparency, or minimum oriented dimensions. Leave all conditions empty to process every selected source.
- **Include a byte-identical copy of the original** adds the original, including metadata, to the delivery. It can have its own filename and subfolder. The app verifies the copy by SHA-256.
- **Shared crop** finds one bounding rectangle around visible pixels in aligned, equally sized PNG masters. It includes faint shadows. Padding is measured in source pixels before scaling.
- **Use the source folder as the default destination** saves directly in that folder, next to the ZIP, or next to the first selected file. An explicit destination takes priority. **Skip outputs larger than the source file** compares file sizes after encoding, with an override per variant.
- **Keep** preserves originals. Replacement needs exactly one output at the original file path. Replacement, moving to the Recycle Bin, and permanent deletion require verified outputs for that source. ZIP sources use **Keep**.

### Rotate and crop photos

Under **More variant options → Rotate and crop**, choose a clockwise rotation of 0°, 90°, 180° or 270°. To crop, enable **Set crop rectangle**. Enter the left and top offsets and the width and height in pixels. The top-left pixel is (0, 0). **Rotate, then crop** uses coordinates in the rotated photo. **Crop, then rotate** uses the upright original, including camera orientation. The variant size applies afterwards. Create two variants to use different crops for a shop image and a banner. Preview the plan to see the order and dimensions, then open the image comparison for supported formats.

**Example** · Rotate an upright 1200 × 800 photo 90° to get 800 × 1200. Crop a 640 × 400 rectangle at (80, 20) and keep the original dimensions to obtain 640 × 400. Cropping that rectangle first and then rotating it gives 400 × 640. The preview flags out-of-bounds crops for individual sources. [Recipe fields and order](cli.md#rotate-and-crop-each-output)

### Size limits and PNG optimization

The [6,000-byte example](gallery.md#limit-the-output-size) shows how the app selects different quality levels for two images in the same batch.

For JPEG, WebP or AVIF, set **File size limit (bytes)** to a value such as `500000` for 500 kB. The app tries lossy quality levels at the selected dimensions. It saves the highest tested quality that fits. **Minimum quality** limits how far it can reduce quality. If all trials exceed the limit, the output is skipped and the smallest tested size is shown.

For AVIF, enter a **Maximum quality** from 0 to 100. Even 100 uses lossy encoding. **Minimum quality** defaults to 0. Leave the limit and quality blank for lossless AVIF. The limit includes metadata. [Example with an 8,000-byte limit](../../examples/avif-8000.json)

For a static PNG, **Adaptive · Lossless PNG** starts with a quick encoder and tests candidates suited to the image. **Smallest file size · Pixel-exact** compares lossless encodings and can choose an exact palette. RGBA-specific presets retain the required color type. Optimization at original size preserves decoded pixels, including alpha and colors under fully transparent pixels. With resizing, verification compares the encoded output with the already resized pixels.

### Copyright and delivery verification

Under **More recipe options**, enable **Edit copyright notice** for supported JPEG, static PNG, and static WebP outputs. Fill empty notices or replace existing ones. To edit only the notice, use **Same as source** and **Original dimensions** and leave quality blank. The preview lists the proposed change for each photo.

Enable **Save a verification manifest during export** before an export that keeps the originals. The file `bildlieferung.json` records verified outputs. Later, choose the same sources and destination and select **Check delivery**. The app identifies missing, changed, and outdated outputs. Review the repair plan before choosing **Regenerate files**. Valid outputs are preserved.

### Completion actions and logs

Choose completion actions for a successful image export. The app can play a sound, open the destination, clear the source list, exit, or request Windows shutdown. The selection applies once. An incomplete export leaves the window and selection available. The app saves the completion report before exiting or requesting shutdown.

Expand **Log** to see the version number and the current local JSONL log and open its folder. On the command line, run `compression-tool --version`. A suffix such as `-dev.2` marks a development build. `-rc.1` marks a release candidate. Installed and development builds use the app profile under `%LOCALAPPDATA%`. The portable app writes to `Daten/Logs`. Logs can contain file paths and technical errors. Check the contents before sharing a log.

## OBS video

Open compatible H.264 recordings in MP4 or MKV format. Supported sources are progressive 8-bit SDR, 4:2:0, with even dimensions and a constant frame rate.

1. Choose **MP4** for H.264 and AAC, or **WebM** for VP9 and Opus. Both keep the original dimensions. **Re-encode** is the default and is required for WebM.
2. Choose one supported AAC source track by its name or number. A track is preselected only when it is the sole audio track and uses AAC. If the recording contains both AAC and Opus, choose the AAC track or **No audio**. A silent recording stays silent.
3. Set a destination and optionally enter **Upload limit in MB**. One MB equals 1,000,000 bytes. The cap applies to the complete file. If it cannot be met, the app reports the smallest tested size and leaves the target unwritten.
4. Click **Check export** and then **Export MP4** or **Export WebM**. The result shows original size, output size, and the difference.

**MP4 without re-encoding.** For a complete H.264 MP4, select **Copy only** and choose one AAC track or **No audio**. The app verifies the copied streams. If the copy exceeds the limit, no output is saved. **Copy when possible** allows re-encoding for MKV sources, unavailable copy support or an oversized copy. Failed verification stops the export. The batch shares one mode, with a separate track and limit for each recording.

[Example with microphone audio and no game sound](gallery.md#choose-an-obs-track)

For multiple recordings, assign a common output format and destination folder. **Apply to all** copies the common upload limit to individual recordings. **Per recording** lets you change a track or limit for one file. Check the batch before exporting. A failed or skipped item does not overwrite an existing destination.

## Audio

[See a WAV recording converted to MP3 at 128 kbit/s.](gallery.md#convert-audio)

Open WAV, FLAC, MP3, M4A, Opus, or Ogg audio files. Choose lossless **FLAC** for supported integer PCM, ALAC, or FLAC up to 24 bits. Pick **MP3**, **M4A (AAC)**, or **Opus** for a lossy export and select a bitrate. **WAV (PCM)** writes uncompressed audio for editing. Tags, cover art, and chapters are omitted.

Choose a file for a single source or a folder for a batch. **Check export** checks the source, format, and destination. **Start export** converts files and shows their sizes and any skipped or failed entries. Existing destinations are preserved.

## Build and test

Build the Windows interface with [Node.js 24 and the Rust and codec tools](../handbuch.md#cli-bauen-und-verwenden). For Windows x64, use MSVC Build Tools from Visual Studio 2022 or later for the targeted linker check (`/WX:4098`). Builds also require Python 3.11 or later to calculate the version. Set `FX_PYTHON` to select a specific interpreter. Numbered builds require a full Git history. Builds from source archives or shallow clones carry the `-dev.0+local` suffix. Run from the repository root.

```powershell
npm.cmd ci --prefix apps/desktop
npm.cmd run build --prefix apps/desktop
cargo build --release --locked -p compression-desktop --features desktop
.\target\release\compression-desktop.exe
```

Development builds and the CLI need FFmpeg and FFprobe on PATH for audio and video. Build the CLI with `cargo build --release --locked -p compression-tool`. The [command-line guide](cli.md) covers reusable plans and recipes.

```powershell
python -m pip install Pillow==13.0.0 playwright==1.58.0
cargo fmt --all -- --check
cargo test --release --locked -p compression-desktop --features desktop
python tests/integration/desktop_windows.py target/release/compression-desktop.exe target/release/compression-tool.exe --language-only
python tests/integration/desktop_windows.py target/release/compression-desktop.exe target/release/compression-tool.exe --updates-only
```

Package with the pinned [BtbN FFmpeg archive](https://github.com/BtbN/FFmpeg-Builds/releases/download/autobuild-2026-09-30-13-08/ffmpeg-n9.0.2-17-g2a571b6068-win64-lgpl-shared-9.0.zip). The packagers check its SHA-256 digest. The installer uses Inno Setup 6. The supplied tests verify the portable data folder, bundled tools, installation and Start menu launch, and uninstallation. Use a test account without a registered installation for the setup integration test. [Packaging commands and further test options](../handbuch.md#windows-app-bauen-und-prüfen)

Start the full Windows and Linux workflow manually from **Actions → Build und Abnahme → Run workflow** and select the intended branch. [GitHub Actions](https://github.com/fxde84/FX-Compress-and-Convert/actions/workflows/build-manuell.yml)
