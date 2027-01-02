# Command-line guide

[Deutsch](../cli.md) · **English** · [All English guides](README.md)

**Development build for 0.3.0** · The new OBS and AVIF features described here are planned for 0.3.0. The stable download is [0.2.0](https://github.com/fxde84/FX-Compress-and-Convert/releases/tag/v0.2.0).

The [stable Windows downloads](https://github.com/fxde84/FX-Compress-and-Convert/releases/latest) contain the desktop app. The extracted [Windows and Linux artifacts](mcp.md#connect-a-client) contain the CLI and MCP binaries at the archive root. The default local build directory is `target/release/`. You can also build them with `cargo build --release --locked -p compression-tool -p compression-mcp`. On Windows the binaries end in `.exe`. For audio and video, keep FFmpeg and FFprobe on PATH.

When testing a pre-release tools package, check the version from the extracted folder first. Run `.\compression-tool.exe --version` in PowerShell or `./compression-tool --version` on Linux. Compare the full version, including the pre-release suffix, with the package version.

## Convert or optimize an image

```sh
compression-tool capabilities
compression-tool plan "input/Image.png" "output/Image.png" --preset fast > plan.json
compression-tool run --plan plan.json
compression-tool run "input/Logo.png" "output/Logo.webp"
compression-tool run "input/Photo.jpg" "output/Photo.jpg" --preset thorough
compression-tool run "input/Poster.psd" "output/Poster.webp"
```

Image planning checks the source, selected operation, and destination. The source hash is checked again on execution. Inputs and outputs should have different paths for ordinary optimization. Existing output files are preserved. Save plans as UTF-8 without a BOM.

Choose a destination extension that matches the desired format, such as `.webp` for WebP. With a PNG source, an extensionless destination such as `output/Logo` keeps the PNG format. This also applies to `destination` in a JSON job. BMP is not a supported output format. For multiple formats, use a recipe with a separate variant for each.

**PNG to WebP.** Direct conversion preserves supported EXIF and XMP. A recipe variant with `{"format":"webp"}` omits both by default, even at the original dimensions. To keep them, enable `resize.metadata.exif` and `resize.metadata.xmp` for that output.

- Lossless PNG optimization uses `fast` by default. Choose `thorough` for a larger search, `adaptive` for content-based trials, or `smallest_pixel_exact` to try an exact palette when appropriate. For required RGBA, use an RGBA preset. Qualifying results preserve decoded pixels, including transparent pixels and the original precision.
- Existing JPEGs can be optimized at the original dimensions without changing the image coefficients. Resizing or lossy re-encoding requires a quality setting. WebP conversion is lossless by default. Use `--webp-lossy 80` to choose lossy compression explicitly.
- Photoshop import reads the stored composite from supported RGB PSD v1 files with 8 bits per channel. A Photoshop document with a missing composite can be saved again with **Maximize PSD and PSB File Compatibility**. Export the composite to WebP.

### Convert AVIF images

`compression-tool run Foto.avif Foto.png` converts a still AVIF image to PNG. Open still 8-bit SDR AVIF images in color or grayscale. The file needs sRGB color information or a matching ICC profile. Straight alpha is supported. The app applies rotation and mirroring from the container. You can open individual files, folders or ZIP archives, compare images and review them in the proof sheet. Processing requires square pixels and a supported color matrix. Each axis is limited to 32,768 pixels. The source file and RGBA buffer each have a 128 MiB limit. Animation, HDR, gain maps, 10-bit and 12-bit images, premultiplied alpha and container cropping are rejected. An original copy preserves the file byte for byte. Use `{"when":{"source_formats":["avif"]}}` to select AVIF sources in a recipe.

### Compare two lossless WebP settings

From the repository root, use fresh destinations with the [example recipe](../../examples/webp-max-lossless.json) and [sample image](../screenshots/bilder-dunkel.png). The first command writes a single file. The second runs a recipe.

```sh
compression-tool run docs/screenshots/bilder-dunkel.png Bild.webp --preset webp_max_lossless
compression-tool run --recipe examples/webp-max-lossless.json --file docs/screenshots/bilder-dunkel.png --output Vergleich
```

The default `fast` uses method 1 and effort 75. `thorough` uses 6/75. `webp_max_lossless` compares 6/75 with 1/100, including requested metadata, and keeps the smaller verified output. The first attempt wins a tie. The extra computation may save zero bytes. Effort controls the search. Setting WebP quality, even to 100, enables lossy encoding. Use WebP output and omit `--webp-lossy`, `quality`, `max_bytes`, `min_quality` and `copy_original`.

| Report field | Example from the tested build |
|---|---|
| `size_change.delta_bytes` | 79,392 output bytes minus 164,598 source bytes gives −85,206 bytes. |
| `webp_selection.saved_vs_thorough_bytes` | 84,656 bytes with Thorough minus 79,392 gives 5,264 additional bytes saved. |
| `webp_selection.attempts`, `candidates`, `selected` | Two attempts with method, effort and size. Here 1/100 wins. |

In recipe reports look under each entry in `outputs`. A missing or null `webp_selection` means no comparison result is available. Check `status` and `verified` as a size rule may skip the write. Results depend on the input and build.

`webp_selection.reason` distinguishes `smallest_verified` from `tie_prefer_thorough`. When image geometry is unchanged, FX can retain existing WebP image data. A lossless input with no smaller result gives `no_savings` after two attempts. Already lossy input gives `existing_lossy_bitstream`, `attempts: 0` and `selected: null`. Editing metadata may still change file bytes. After a crop or resize, lossless encoding applies to the edited image.

## Convert audio

```sh
compression-tool audio inspect "Recordings/Intro.wav"
compression-tool audio run "Recordings/Intro.wav" "Archive/Intro.flac"
compression-tool audio plan "Recordings/Intro.wav" "Web/Intro.mp3" --bitrate-kbps 96 > audio-plan.json
compression-tool run --plan audio-plan.json
```

The destination ending selects the codec. `.flac` supports lossless compression for integer PCM, ALAC, and FLAC up to 24 bits. `.wav` writes uncompressed PCM. `.mp3`, `.m4a` (AAC), and `.opus` use a selected bitrate of 64, 96, 128, 192, or 256 kbit/s. The default is 128 kbit/s. MP3 supports mono and stereo and has lower bitrate limits at low sample rates. Opus outputs 48 kHz. Tags, cover art, and chapters are omitted. Reports list the input and measured output sizes.

## Convert OBS recordings

```sh
compression-tool video inspect "Recordings/Stream.mkv"
compression-tool video plan "Recordings/Stream.mkv" "Web/Clip.webm" --audio-stream 2 --max-bytes 25000000 > video-plan.json
compression-tool run --plan video-plan.json
compression-tool video run "Recordings/Stream.mkv" "Web/Clip.mp4" --audio-stream 2
```

The source must be supported H.264 in MP4 or MKV, progressive 8-bit SDR 4:2:0, with even dimensions and a constant frame rate. MP4 outputs H.264 with AAC. WebM outputs VP9 with Opus. `video inspect` lists the absolute stream index for each audio track. Use the chosen AAC track index with `--audio-stream`. If the only audio track is AAC, it is selected automatically. A silent source stays silent. The optional `--max-bytes` caps the complete output. If the limit cannot be met, the report sets `byte_limit_unmet` and includes `smallest_tested_bytes`. Dimensions and frame rate are preserved. For a silent export, compare the last frame with the source. Audio extending beyond the last frame can increase the displayed duration of the source file.

For MP4, `--mode reencode` is the default. `copy_only` copies H.264 from a complete MP4 with one optional AAC track. `copy_if_possible` allows re-encoding for MKV, unavailable copy support or an oversized copy. Verification and write errors stop the export. WebM requires `reencode`. Set `mode` at batch level and `audio_stream_index` or `no_audio` per item. In the plan and report, `streams.video` and `streams.audio` each show `index`, `action` and `reason`. `copy_bytes` measures the complete copy even if re-encoding follows. Size depends on the FFmpeg build.

Run these examples from the repository root with unused destination names.

```sh
compression-tool video plan tests/fixtures/obs-hybrid-2spuren.mp4 Clip.mp4 --mode copy_only --audio-stream 1
compression-tool video run tests/fixtures/obs-hybrid-2spuren.mp4 Clip.mp4 --mode copy_only --audio-stream 1
compression-tool video run tests/fixtures/obs-hybrid-2spuren.mp4 Silent.mp4 --mode copy_only --no-audio
```

For a batch, save a job like this as `batch.json`. Paths are relative to the job file.

```json
{
  "output_root": "Web",
  "format": "webm",
  "items": [
    {"source": "Recordings/First.mkv", "audio_stream_index": 2, "max_bytes": 25000000},
    {"source": "Recordings/Second.mp4", "audio_stream_index": 1, "max_bytes": 10000000}
  ]
}
```

```sh
compression-tool video plan --batch batch.json > batch-plan.json
compression-tool run --plan batch-plan.json --progress
```

## Reusable image recipes

Plans list destination paths, sizes, operations, and image hashes. A recipe describes the intended outputs and can be reused with a source folder, a ZIP, or individual files. Each `outputs` entry can define a size, format, codec preset, quality, metadata, subfolder, and optional source conditions.

```sh
compression-tool plan --recipe examples/mehrgroessen.json --input "Images" --output "Delivery" > image-plan.json
compression-tool run --plan image-plan.json --progress > report.json
compression-tool run --recipe examples/mehrgroessen.json --input "Images.zip" --output "Delivery" --progress
compression-tool plan --recipe examples/mehrgroessen.json --file "Photos/Lake.jpg" --file "Studio/Portrait.jpg" --output "Delivery"
```

- Use repeated `--include-source` arguments to select folder-relative files or full ZIP entry names. For separate files, repeat `--file` in the desired order. Folder and ZIP imports preserve relative subfolders unless `preserve_folders` is false.
- Use `name` at recipe or variant level, for example `{name}_{original_width}x{original_height}_{width}x{height}`. The CLI adds the extension. `{index}` identifies the source within the job. `label` names the variant in the editor and report. [Complete naming token table](../cli.md#mehrgrößen-rezepte-für-ordner-und-zip)
- Use `when` on a variant for source format, minimum oriented dimensions, or transparency. Use `copy_original` for a verified, byte-identical copy. `skip_if_larger` skips a larger candidate and can be overridden per variant. `use_input_folder` supplies a default destination. An explicit `--output` takes precedence.
- For AVIF, `max_bytes` requires an explicit `quality` from 0 to 100. Even 100 is lossy. `min_quality` defaults to 0. Up to eight trials determine the highest tested quality that fits, including metadata. With neither a limit nor quality, AVIF output is lossless. The [example recipe](../../examples/avif-8000.json) tests 35 to 85. Put `tests/fixtures/avif-astronaut.png` alone in `Photos` and use a fresh destination.

```sh
compression-tool plan --recipe examples/avif-8000.json --input Photos --output Export
compression-tool run --recipe examples/avif-8000.json --input Photos --output Export
```

In the Windows test using Fast, the example produced 7,803 bytes at quality 69. With a one-byte limit, the output was skipped. The smallest trial was 2,722 bytes at quality 35.

- For JPEG and WebP, `max_bytes` accepts optional `min_quality` and `quality` settings. For all three formats, the search uses the requested output dimensions. When all candidates exceed the cap, the report records the smallest candidate and skips the variant.
- Source originals are kept by default. Replacement requires one variant planned at the original path and all associated outputs to pass verification. Moving originals to the Recycle Bin or deleting them also requires verified outputs. ZIP inputs keep their originals.
- Scaling supports width, height, percentage, short edge, long edge, and a box with a fit mode. The shared-crop feature applies one visible-content rectangle before generating all sizes. Metadata policies and format-specific restrictions are documented per output. [Format and metadata reference](../cli.md#formate-bei-größenänderungen)

Each output can specify `resize.photo_edit` with a clockwise `rotation` of 0, 90, 180, or 270 degrees and an optional `crop` object containing `x`, `y`, `width`, and `height` in pixels. The default `order` is `rotate_then_crop`. Use `crop_then_rotate` for coordinates before rotation. Both operate after display orientation and any shared series crop and before resizing. Use `"size":{"mode":"original"}` to keep the edited dimensions. [JSON example](../cli.md#drehen-und-zuschneiden-pro-ausgabe)

### Rotate and crop each output

Place this fragment inside an entry in `outputs`. It rotates 90° clockwise and then crops a 640 × 400 rectangle starting at (80, 20) in the rotated image. The same fields work in MCP image recipes.

```json
{"resize":{"size":{"mode":"original"},"photo_edit":{"rotation":90,"order":"rotate_then_crop","crop":{"x":80,"y":20,"width":640,"height":400}}}}
```

Rotation accepts 0 (default), 90, 180 or 270 degrees. Omit `crop` to skip cropping. The default `rotate_then_crop` uses coordinates after rotation. With `crop_then_rotate` the crop comes first. Stored orientation and any shared series crop apply before both operations. Coordinates start at (0, 0). Planning checks the bounds for every source. Scaling follows both edits. [Tests for both orders](../../tests/integration/photo_edit.py)

## Reports, progress, and resources

Commands return JSON on stdout. `--help` prints command help. Exit code `0` indicates a valid query, plan, or successful run. `1` indicates a failure, including an unmet video limit. `130` indicates cancellation. `--progress` writes JSON lines to stderr and keeps the final report on stdout. When you resume a saved plan, sources are verified and occupied destinations are skipped.

Check `outputs[]` even after exit code 0. An image job can finish as `completed` with individual outputs marked `skipped` for `byte_limit_unmet`. No file is written for those variants. A single video that misses its limit returns exit code 1.

For image batches, the report lists outputs in job order. `size_change` reports the signed byte and percent difference for a written file. `size_totals` counts each source with a successful output once. `performance` records available resources and peak reservations. Set limits per job with `--threads` and `--ram-mib`. `BILDKERN_THREADS` and `BILDKERN_RAM_MIB` can set process-level limits.

To continue a CLI batch, repeat `run --plan` with the same saved plan. The CLI rechecks sources and skips occupied destinations. [MCP image recovery](mcp.md#resume-an-image-job) uses the job ID, verifies saved outputs and blocks on conflicts.

Keep the delivery manifest to check an export later, identify missing or changed results, and repair only the affected files. [Delivery verification](delivery.md)
