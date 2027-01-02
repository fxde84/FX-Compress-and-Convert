# FX Compress & Convert roadmap

[Deutsch](../../ROADMAP.md) · **English** · [Project overview](../../README.md) · [Releases](https://github.com/fxde84/FX-Compress-and-Convert/releases)

## For version 0.2.0

See the [release notes](https://github.com/fxde84/FX-Compress-and-Convert/releases/tag/v0.2.0) for the features included in 0.2.0.

| Area | What you can do |
| --- | --- |
| [Edit images](handbook.md#rotate-and-crop-photos) | Create a square crop and a wide banner from one photo. Each output can have its own rotation and crop. Review the batch in a compact results view. |
| [Metadata](handbook.md#edit-metadata) | Browse files from Images, Video and Audio together, edit supported fields and save a copy of the selected file. |
| [Lossless WebP](handbook.md#compare-lossless-webp-settings) | Compare two settings. See both the size change from the source and the extra savings over Thorough. |
| [Large MCP image jobs](mcp.md#large-image-jobs) | Check folder access, review long plans one page at a time and recover missing outputs after an interruption. |

## Up next

**Planned for 0.3.0** · Copy compatible OBS recordings to MP4 with one selected audio track or no audio. Open still AVIF images and process them in batches. Set a hard byte limit for lossy AVIF exports.

[Choose an OBS track](gallery.md#choose-an-obs-track) · [Open AVIF images](gallery.md#open-avif-images) · [Limit the output size](gallery.md#limit-the-output-size)

## Then

| Area | Possible improvements |
| --- | --- |
| **Photos and graphics** | Compare JPEG and PNG settings for photos, screenshots and graphics. Save space on a photo while protecting small colored text in a graphic. |
| **Quality checks** | Mark important areas once and check them at several output sizes. Inspect whether a change at an edge appeared during resizing or compression. |
| **Video** | Open more AV1 and HEVC recordings, export AV1 and use compatible graphics hardware for faster encoding. Available options will depend on your device. |
| **Audio** | Save individual tracks from a recording, measure loudness and peaks, and adjust levels when needed. |

## Later

### Find suitable settings automatically

Choose the allowed formats, what to preserve and the maximum file size. FX could test suitable options and explain its choice. If none meets every requirement, you will see why.

### Create several outputs from one source

One job could turn an OBS recording into a video with game audio, a separate microphone track and a silent video. Check each track and destination before starting.

### Set a size limit for the whole package

If an upload must fit within 25 MB, video, images and audio can share that limit. You choose which files must stay unchanged. For ZIP exports the finished archive size will count.

## Ideas under consideration

These ideas have no set order yet.

- Watched folders and shortcuts in Windows Explorer for recurring tasks
- Image recipes with mirroring, background colors, a focal point selected by clicking and watermarks
- More options for animated images, JPEG XL, video trimming and subtitles
- A preview of which files would change with new compression settings before exporting again
- Website images in multiple sizes with matching HTML examples

## What stays the same

Processing stays local. Lossless compression stays the default for images. Changes to dimensions, quality and audio tracks should be clear before you export.

[Suggest a feature or describe a use case](https://github.com/fxde84/FX-Compress-and-Convert/issues) · [Windows guide](handbook.md)
