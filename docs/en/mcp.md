# Local MCP server

[Deutsch](../mcp.md) · **English** · [All English guides](https://github.com/fxde84/FX-Compress-and-Convert/blob/main/docs/en/README.md)

`compression-mcp` exposes local image, audio, and video operations over MCP via STDIO on Windows and Linux. A client starts the executable with a source folder and a destination folder that you grant it access to. The CLI and MCP programs are in the manually built platform artifacts. To build them locally, run `cargo build --release --locked -p compression-mcp -p compression-tool`.

**Development build for 0.3.0** · The new OBS and AVIF features described here are planned for 0.3.0. The stable download is [0.2.0](https://github.com/fxde84/FX-Compress-and-Convert/releases/tag/v0.2.0).

Check `tools/list` for the connected server's tools. Older builds may return different responses. [Stable releases](https://github.com/fxde84/FX-Compress-and-Convert/releases/latest)

When testing a pre-release tools package, start a new session after replacing the server. Compare `serverInfo.version` in the `initialize` response or `server.version` from `get_capabilities({})` with the full package version. If they differ, check the executable path in your client.

**Linux x64.** The same CLI and MCP package was tested on Ubuntu 24.04 and 26.04. For audio and video, make sure the server can find `ffmpeg` and `ffprobe` on its PATH. If an older development package reports `GLIBC_2.43` at startup on Ubuntu 24.04, use a package tested on Ubuntu 24.04.

## Connect a client

Extract the `compression-tool-Windows-x64` or `compression-tool-Linux-x64` build artifact. The root contains `compression-mcp`, `compression-tool` (both with `.exe` on Windows) and `LICENSE`. The archive also includes `licenses/`, `tools/install_mcp.py`, both guides in `docs/mcp.md` and `docs/en/mcp.md`, and sample recipes in `examples/`. On Linux run `chmod +x compression-mcp compression-tool` in the extracted directory.

Create source and output folders. Configure your MCP client to start a local STDIO server with the executable and arguments below. Replace the three paths with your own. On Linux use absolute paths and the executable name `compression-mcp`. Enter the arguments separately if your client provides a list.

```text
D:/Tools/FX-Compress-Convert/compression-mcp.exe --source-root D:/Media/Source --output-root D:/Media/Exports
```

Start a new session and call `get_capabilities({})`. Check the executable path, version and SHA-256 under `server` as well as `source_root` and `output_root`. Tool paths are relative to the appropriate root. Call `check_access({})` and look for `source_readable: true` and `output_writable: true`. The write test uses temporary objects. The server checks access again at export. Use `check_images` to verify a known file. If startup fails, check stderr for the affected argument and folder. On Windows the client must allow the process to resolve both full paths.

### Keep the executable path across updates

Run the binary directly or install it in a fixed location with Python 3.11 or later. Stop the server before updating. Run the command for your system from the extracted archive. For a local build run it from the repository root and prefix the binary name with `target/release/`.

```powershell
python tools/install_mcp.py --binary .\compression-mcp.exe
```

```sh
python3 tools/install_mcp.py --binary ./compression-mcp
```

The default paths are `%LOCALAPPDATA%\FX Compress Convert\MCP\compression-mcp.exe` and `~/.local/bin/compression-mcp`. Use `--directory` to select another directory and optionally `--sha256` to check the binary against an expected digest. A mismatch leaves the installed file intact. The helper does not download files.

Point the client at the installed executable and keep the two folder arguments. To restore the last replaced binary from `.previous`, run `python tools/install_mcp.py --rollback` (use `python3` on Linux) with the same custom directory if applicable. Restart the connection and verify identity and access after each change. An older build may lack recovery support.

## Plan, export, and verify

- **Images**. Use `check_images` with `files` to inspect PNG, JPEG, WebP, TIFF, HEIC, AVIF, GIF and PSD files. Pass `recipe` as an object, exactly one of `input` (folder or ZIP) and `files` (individual files), and `output` to `plan_job`. Optional positive integers `threads` and `ram_mib` limit resources. Check the [plan and any additional pages](#large-image-jobs) before exporting.
- **Audio**. Call `inspect_audio` with `{"source":"Recordings/Intro.wav"}`. Then call `plan_audio` with `{"source":"Recordings/Intro.wav","destination":"Web/Intro.mp3","bitrate_kbps":96}`. Omit the bitrate for FLAC and WAV.
- **Video**. Call `inspect_video` with `{"source":"Recordings/Stream.mkv"}`. Use the absolute index of the chosen AAC track in `plan_video`. For example, `{"source":"Recordings/Stream.mkv","destination":"Web/Clip.webm","audio_stream":2,"max_bytes":25000000}`. If the only audio track is AAC, it is selected automatically. A silent source stays silent. [Supported formats and batch schema](https://github.com/fxde84/FX-Compress-and-Convert/blob/main/docs/en/cli.md#convert-obs-recordings)
- **Copy OBS streams**. Use `plan_video` with `{"source":"Stream.mp4","destination":"Clip.mp4","mode":"copy_only","audio_stream":1}`. Replace `audio_stream` with `no_audio: true` for silent output. `copy_if_possible` allows re-encoding for MKV, unavailable copy support or an oversized copy. The default and WebM use `reencode`. Check `streams.video`, `streams.audio` and the measured `copy_bytes` in the report.

- **Execute and track**. Pass the approved `plan_id` to `run_job`. Use the returned `job_id` with `get_job_status`, `cancel_job`, and `get_report`. Repeating `run_job` for the same plan ID returns the same run. The server keeps originals and skips occupied regular destinations on fresh exports. One export runs at a time per connection. The session holds up to 32 entries in memory, evicting the oldest inactive one when necessary.
- **Delivery verification**. Set `delivery_mode` to `record` during the first image export. Later plan with `delivery_mode: "check"` and read additional entries with `get_delivery_page`. Only run the repair after reviewing the plan. [Delivery verification](https://github.com/fxde84/FX-Compress-and-Convert/blob/main/docs/en/delivery.md)

Tool schemas are available through `tools/list`. Successful calls return JSON in `structuredContent`. Inspect `isError` for a failed call and check the final job status independently because a completed request can report individual output errors. `get_capabilities` reports available codecs and presets. The `workload` details help estimate remaining work, including pending PNG optimizations.

### Plan a video batch

Pass `output_root`, `format` and `items` to `plan_video_batch`. The optional `mode` applies to the whole batch. Each item takes a `source` and an optional `max_bytes` for the complete output. Choose either `audio_stream_index` from `inspect_video` or `no_audio: true` per recording. Only the first output includes audio in this example.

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

## Check and convert AVIF images

Use `check_images` with `{"files":["Foto.avif"]}` to check the format. For `plan_job`, select an AVIF file, folder or ZIP. Still 8-bit SDR images require sRGB or a matching ICC profile. For AVIF output with a byte limit, specify `quality` from 0 to 100. Even 100 is lossy. Leave both settings blank for lossless output.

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

Check each output in the report even if the job is `completed`. `byte_limit.selected_quality` identifies the chosen quality and `byte_limit.smallest_bytes` the smallest measured size. If no trial fits, the output is `skipped` with reason `byte_limit_unmet` and no file is written for that variant.

## Large image jobs

For this example, put static 8-bit RGB or RGBA PNGs in `Master` and choose an unused output folder. Omit `quality`, `max_bytes` and `min_quality` for this lossless comparison. The report's `webp_selection.saved_vs_thorough_bytes` measures extra savings over Thorough. Keep the entire request for recovery. Pass this object to `plan_job`.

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

1. With `background: true`, save the returned `planning_id`. In the same session, call `get_plan_status({"planning_id":"…"})` while the status is `planning`. Collect the result before starting another background plan. Without this option, the initial call waits for the plan.
2. On `ready`, check the `plan_id`, warnings, conflicts and counts. In `mode: "full"`, `plan` contains all inputs. Above 100 rows or 128 KiB of native plan JSON, `summary` omits `plan.inputs`. Older clients without paging need smaller jobs. If the mode is `blocked`, inspect the error pages, fix the problem and plan again. A blocked plan cannot run.
3. Before starting the job, call `get_plan_page({"plan_id":"…","offset":0,"limit":50})`. Read `rows` and continue at each `next_offset` until it is `null`. The `output` rows have zero-based `input_index` and `output_index` values and a RAM estimate per source. Skipped conditional variants follow as `omitted` rows. The default is 50 rows, with a range of 1–100 and a 128 KiB limit on the native JSON array. The complete MCP message can be larger. Resolve oversized rows before export.
4. Pass the reviewed `plan_id` to `run_job` and keep the returned `job_id`. Follow progress with `get_job_status`, or request cancellation with `cancel_job` in the same session. Check the [report](#large-reports).

### Resume an image job

Choose unique, repeatable names from the first export, such as `{name}_{width}` for variants with different widths. Using `{time}` or `{date}` can change the destination paths when you plan again.

Reconnect with **both original roots** and use `list_jobs({})` for saved image jobs, newest first. Optional `offset` and `limit` select a page of `jobs`. Continue at `next_offset` until it is `null`. Their `job_id` still works for status and saved reports. Both `planning_id` and `plan_id` are session-specific. Normal cancellation produces a report. A terminated process may leave an `interrupted` job without a final report. Replanning checks which files actually exist.

1. Repeat the original `plan_job` request with an additional top-level `"resume_job_id": "job-…"`. Always use the most recent job ID in the chain.
2. Review `resume.reused`, `resume.pending` and the new plan pages. Matching files with saved verification records stay intact. Missing files will be rebuilt. Changed sources, recipes or outputs and occupied paths without proof block recovery. Resolve the conflict or start a fresh job in an empty destination.
3. Call `run_job` with the **new** `plan_id` and save the new `job_id`. Retained results have status `reused`.

Keep `.bildkompression-auftraege` and `.bildkompression-berichte` private in the output root. Exclude them when sharing images. Recovery applies to regular MCP image exports including `delivery_mode: "record"`. Older jobs without these records, delivery repairs, audio and video are outside its scope.

## Large reports

Read the final status with `get_job_status`. When saving succeeds, `report_file` provides the path relative to the output root, byte count, and SHA-256. The file is stored as `.bildkompression-berichte/<job-id>-<sha256>.json`. It stays available after the MCP session ends.

- `get_report` with `view: "summary"` returns the counts. Standard responses also include the full report when the native JSON is up to 128 KiB.
- For output details, use `{"job_id":"…","view":"page","offset":0,"limit":50}`. Read `next_offset` for the next page until it is `null`. A page is limited to 100 rows and 128 KiB of native row JSON.
- If `report_file_error` is present, read the report in the current session and check storage and permissions. After reconnecting with the same roots, use the saved image job ID with `get_report`. For other job types open the saved report file after the session ends.

## Example with an icon catalog

Use four 512 × 512 RGBA masters and the [four-size recipe](../../examples/icon-katalog.json). Plan with `input: "Master"` and a new output folder. Review all sixteen destinations, run the plan, and verify the actual dimensions, transparency, and source and output checksums. Compare `rgba16_sha256` at original size for decoded PNG pixels. Use the [master-copy recipe](../../examples/icon-katalog-original-und-kleingroessen.json) if you need byte-for-byte copies, and compare `output_sha256` with `plan.source_sha256`.

For a missing 128 px output, use the [128 px recipe](../../examples/icon-katalog-128.json) with one file and a new output folder. Check the planned target, run the plan, and verify the resulting image before adding it to the catalog.
