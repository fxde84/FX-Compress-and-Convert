//! Decide on the requested streams before launching any encoder.
use super::{Container, Profile, VideoPlan, VideoSource, check_cancel, command, execute};
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};
use std::path::Path;
use std::sync::atomic::AtomicBool;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Mode {
    #[default]
    Reencode,
    CopyOnly,
    CopyIfPossible,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Action {
    Copy,
    Reencode,
    Omit,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Reason {
    Compatible,
    Requested,
    NoAudio,
    SilentSource,
    MkvSource,
    LimitExceeded,
    CopyUnavailable,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Stream {
    pub index: Option<u32>,
    pub action: Action,
    pub reason: Reason,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Streams {
    pub video: Stream,
    pub audio: Stream,
}

impl Streams {
    fn new(source: &VideoSource, audio: Option<u32>, reason: Reason) -> Self {
        let action = if reason == Reason::Compatible {
            Action::Copy
        } else {
            Action::Reencode
        };
        let video = Stream {
            index: Some(source.video_stream_index),
            action,
            reason,
        };
        let audio = if audio.is_some() {
            Stream {
                index: audio,
                action,
                reason,
            }
        } else {
            Stream {
                index: None,
                action: Action::Omit,
                reason: if source.audio_tracks.is_empty() {
                    Reason::SilentSource
                } else {
                    Reason::NoAudio
                },
            }
        };
        Self { video, audio }
    }

    pub(super) fn over_limit(plan: &VideoPlan) -> Self {
        Self::new(&plan.source, plan.audio_stream_index, Reason::LimitExceeded)
    }
}

fn formats(option: &str, cancel: &AtomicBool) -> Result<String> {
    let output = execute(command("ffmpeg")?.args(["-hide_banner", option]), cancel)?;
    Ok(String::from_utf8_lossy(&output).into_owned())
}

fn supports(list: &str, format: &str) -> bool {
    list.lines()
        .filter_map(|line| line.split_whitespace().nth(1))
        .any(|names| names.split(',').any(|name| name == format))
}

pub(super) fn copy_supported(cancel: &AtomicBool) -> Result<bool> {
    let muxers = formats("-muxers", cancel)?;
    Ok(supports(&muxers, "mp4")
        && supports(&muxers, "streamhash")
        && supports(&formats("-demuxers", cancel)?, "mov"))
}

pub(super) fn decide(
    source: &VideoSource,
    audio: Option<u32>,
    mode: Mode,
    profile: Profile,
    cancel: &AtomicBool,
) -> Result<Streams> {
    let reason = if mode == Mode::Reencode {
        Reason::Requested
    } else {
        ensure!(
            profile == Profile::Mp4,
            "Für WebM bitte „Neu kodieren“ wählen."
        );
        // The input probe already requires H.264 and selected_audio checks AAC.
        if Container::detect(&source.path)? != Container::Mp4 {
            ensure!(
                mode != Mode::CopyOnly,
                "Direkte Übernahme aus MKV ist noch nicht verfügbar."
            );
            Reason::MkvSource
        } else if !copy_supported(cancel)? {
            ensure!(
                mode != Mode::CopyOnly,
                "FFmpeg benötigt MOV-Eingabe, MP4-Ausgabe und streamhash für die direkte Übernahme."
            );
            Reason::CopyUnavailable
        } else {
            Reason::Compatible
        }
    };
    Ok(Streams::new(source, audio, reason))
}

fn mapped(source: &VideoSource, audio: Option<u32>) -> Result<std::process::Command> {
    let mut cmd = command("ffmpeg")?;
    cmd.args(["-hide_banner", "-nostdin", "-v", "error", "-xerror", "-y"]);
    cmd.arg("-copyts");
    Container::Mp4.input(&mut cmd, &source.path);
    cmd.arg("-map")
        .arg(format!("0:{}", source.video_stream_index))
        .args(["-c:v", "copy"]);
    if let Some(index) = audio {
        cmd.arg("-map")
            .arg(format!("0:{index}"))
            .args(["-c:a", "copy"]);
    } else {
        cmd.arg("-an");
    }
    cmd.args(["-map_metadata", "-1", "-map_chapters", "-1"]);
    Ok(cmd)
}

// Hash only compressed stream payloads. The MP4 index and interleaving may change.
// Request the one-line-per-stream layout explicitly. FFmpeg 9.1 defaults to
// format 2, which also includes container-dependent headers.
fn hashes(source: &VideoSource, audio: Option<u32>, cancel: &AtomicBool) -> Result<Vec<u8>> {
    let mut cmd = mapped(source, audio)?;
    cmd.args([
        "-f",
        "streamhash",
        "-hash",
        "sha256",
        "-format_version",
        "1",
        "-",
    ]);
    let lines = execute(&mut cmd, cancel)?;
    ensure!(
        valid_hashes(std::str::from_utf8(&lines)?, audio.is_some()),
        "Ausgabeprüfung: Unvollständige Prüfsummen der Videodatei"
    );
    Ok(lines)
}

fn valid_hashes(hashes: &str, with_audio: bool) -> bool {
    // The explicit maps always put video first, then the selected audio track.
    let mut lines = hashes.lines();
    let mut matches = |prefix: &str| {
        lines
            .next()
            .and_then(|line| line.strip_prefix(prefix))
            .is_some_and(|hash| hash.len() == 64 && hash.bytes().all(|b| b.is_ascii_hexdigit()))
    };
    matches("0,v,SHA256=") && (!with_audio || matches("1,a,SHA256=")) && lines.next().is_none()
}

pub(super) fn copy(plan: &VideoPlan, path: &Path, cancel: &AtomicBool) -> Result<VideoSource> {
    let mut cmd = mapped(&plan.source, plan.audio_stream_index)?;
    cmd.args(["-movflags", "+faststart", "-f", "mp4"]).arg(path);
    execute(&mut cmd, cancel)?;
    let output = super::verify_output(plan, Profile::Mp4, Action::Copy, path, cancel)?;
    check_cancel(cancel)?;
    let audio = output.audio_tracks.first().map(|t| t.index);
    ensure!(
        hashes(&plan.source, plan.audio_stream_index, cancel)? == hashes(&output, audio, cancel)?,
        "Ausgabeprüfung: Die übernommenen Spurdaten weichen von der Quelle ab"
    );
    super::probe::verify_timing(&plan.source, plan.audio_stream_index, &output, cancel)?;
    Ok(output)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn stream_hashes_require_one_complete_digest_per_mapped_track() {
        let video = format!("0,v,SHA256={}", "ab".repeat(32));
        let audio = format!("1,a,SHA256={}", "cd".repeat(32));
        assert!(valid_hashes(&video, false));
        assert!(valid_hashes(&format!("{video}\r\n{audio}\r\n"), true));
        assert!(!valid_hashes(&video, true));
        assert!(!valid_hashes(&format!("{video}\n{audio}"), false));
        assert!(!valid_hashes(&format!("{video}\n{video}"), true));
        assert!(!valid_hashes(&format!("{audio}\n{video}"), true));
        assert!(!valid_hashes(&video[..video.len() - 1], false));
        assert!(!valid_hashes(&video.replace("ab", "zz"), false));
    }

    #[test]
    fn muxers_and_demuxers_require_exact_names() {
        assert!(supports(" D  mov,mp4,m4a,3gp,3g2,mj2  QuickTime", "mov"));
        assert!(supports("  E  mp4   MP4 (MPEG-4 Part 14)", "mp4"));
        assert!(!supports("  E  ipod   iPod H.264 MP4", "mp4"));
        assert!(!supports("  E  hash   streamhash", "streamhash"));
    }

    #[test]
    fn mode_defaults_to_reencode_and_rejects_unknown_names() {
        assert_eq!(Mode::default(), Mode::Reencode);
        assert!(serde_json::from_str::<Mode>(r#""auto""#).is_err());
        assert_eq!(
            serde_json::from_str::<Mode>(r#""copy_if_possible""#).unwrap(),
            Mode::CopyIfPossible
        );
    }
}
