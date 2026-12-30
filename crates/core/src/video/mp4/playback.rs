//! Retain a trailing video edit when remuxing exposes a hidden reference picture.
//! Only inspect and modify the temporary MP4 written by our explicit FFmpeg maps.
use super::{Atoms, MAX_HEADERS};
use crate::media::{command, execute};
use crate::video::{Container, VideoSource};
use anyhow::{Context, Result, ensure};
use std::fs::OpenOptions;
use std::io::{Read, Seek, SeekFrom, Write};
use std::ops::Range;
use std::path::Path;
use std::sync::atomic::AtomicBool;

struct DurationField {
    offset: u64,
    wide: bool,
    ticks: u64,
}

impl Atoms<'_> {
    fn child(&mut self, mut range: Range<u64>, kind: &[u8; 4]) -> Result<Range<u64>> {
        while let Some(atom) = self.next(&mut range)? {
            if &atom.kind == kind {
                return Ok(atom.body);
            }
        }
        anyhow::bail!("Ausgabeprüfung: MP4-Box {:?} fehlt", kind)
    }

    fn bytes<const N: usize>(&mut self, body: &Range<u64>, offset: u64) -> Result<[u8; N]> {
        ensure!(
            offset + N as u64 <= body.end - body.start,
            "Unvollständige MP4-Zeitangabe"
        );
        self.file.seek(SeekFrom::Start(body.start + offset))?;
        let mut bytes = [0; N];
        self.file.read_exact(&mut bytes)?;
        Ok(bytes)
    }

    // Version 1 doubles the width of creation/modification times and durations.
    fn duration_field(&mut self, body: &Range<u64>, offset: u64) -> Result<DurationField> {
        let [version] = self.bytes(body, 0)?;
        ensure!(version <= 1, "Unbekannte MP4-Zeitversion");
        let wide = version == 1;
        // elst starts with flags and entry count, without creation timestamps.
        let offset = if wide && offset != 8 {
            offset + 8
        } else {
            offset
        };
        let ticks = if wide {
            u64::from_be_bytes(self.bytes(body, offset)?)
        } else {
            u32::from_be_bytes(self.bytes(body, offset)?) as u64
        };
        Ok(DurationField {
            offset: body.start + offset,
            wide,
            ticks,
        })
    }

    fn shorten(&mut self, field: &DurationField, ticks: u64) -> Result<()> {
        ensure!(ticks <= field.ticks, "Ungültige Verlängerung der MP4-Spur");
        self.file.seek(SeekFrom::Start(field.offset))?;
        if field.wide {
            self.file.write_all(&ticks.to_be_bytes())?;
        } else {
            self.file.write_all(&u32::try_from(ticks)?.to_be_bytes())?;
        }
        Ok(())
    }
}

// Use presentation order, not file order. With B frames the last picture
// can precede the last two packets and still be needed for decoding them.
fn tail(path: &Path, index: u32, end: f64, cancel: &AtomicBool) -> Result<Vec<(i64, bool)>> {
    // A seek close to EOF can return an empty or partial packet list even on
    // successful exit. Require evidence at the boundary, retry from farther
    // back, and avoid seeking altogether for short clips.
    for lookback in [2.0, 5.0, 10.0] {
        let mut cmd = command("ffprobe")?;
        cmd.args(["-v", "error", "-select_streams", &index.to_string()]);
        if end > lookback {
            cmd.args(["-read_intervals", &format!("{:.6}%", end - lookback)]);
        }
        cmd.args(["-show_entries", "packet=pts_time,flags", "-of", "csv=p=0"]);
        Container::Mp4.input(&mut cmd, path);
        let output = execute(&mut cmd, cancel)?;
        let mut packets = Vec::new();
        for line in std::str::from_utf8(&output)?
            .lines()
            .filter(|s| !s.is_empty())
        {
            let mut fields = line.split(',');
            let pts = fields.next().context("Bildzeit fehlt")?.parse::<f64>()?;
            let flags = fields.next().context("Bildmarkierung fehlt")?;
            if pts >= end - 0.5 {
                packets.push(((pts * 1e6).round() as i64, flags.contains('D')));
            }
        }
        packets.sort_unstable();
        if packets
            .last()
            .is_some_and(|&(pts, _)| pts >= (end * 1e6).round() as i64 - 2000)
        {
            return Ok(packets);
        }
    }
    anyhow::bail!("Ausgabeprüfung: Videopakete an der Wiedergabegrenze fehlen")
}

pub(in crate::video) fn restore_end(
    source: &VideoSource,
    path: &Path,
    end: f64,
    cancel: &AtomicBool,
) -> Result<()> {
    let file = OpenOptions::new().read(true).write(true).open(path)?;
    let top = 0..file.metadata()?.len();
    let mut atoms = Atoms {
        file,
        headers_left: MAX_HEADERS,
        cancel,
    };
    let movie = atoms.child(top, b"moov")?;
    let mvhd = atoms.child(movie.clone(), b"mvhd")?;
    let duration = atoms.duration_field(&mvhd, 16)?;
    let scale = u32::from_be_bytes(atoms.bytes(&mvhd, if duration.wide { 20 } else { 12 })?);
    ensure!(scale > 0, "MP4-Zeitbasis fehlt");
    let track = atoms.child(movie.clone(), b"trak")?;
    let header = atoms.child(track.clone(), b"tkhd")?;
    let video = atoms.duration_field(&header, 20)?;
    // Ignore ordinary movie-timescale rounding. Avoid a packet scan for normal copies.
    if video.ticks as f64 / scale as f64 <= end + 0.002 {
        return Ok(());
    }
    let edts = atoms.child(track.clone(), b"edts")?;
    let elst = atoms.child(edts, b"elst")?;
    ensure!(
        u32::from_be_bytes(atoms.bytes(&elst, 4)?) == 1,
        "Mehrteilige MP4-Schnittliste"
    );
    let edit = atoms.duration_field(&elst, 8)?;
    if edit.ticks as f64 / scale as f64 <= end + 0.002 {
        return Ok(());
    }
    let before = tail(&source.path, source.video_stream_index, end, cancel)?;
    if !matches!(before.last(), Some((_, true))) {
        return Ok(());
    }
    ensure!(
        edit.ticks == video.ticks,
        "Widersprüchliche MP4-Schnittdauer"
    );
    let ticks = (end * scale as f64).round() as u64;
    // Durations in elst, tkhd and mvhd use the movie clock. Preserve any
    // longer audio track and leave the media clock and sample tables alone.
    let mut longest = ticks;
    let mut rest = track.end..movie.end;
    while let Some(atom) = atoms.next(&mut rest)? {
        if &atom.kind == b"trak" {
            let header = atoms.child(atom.body, b"tkhd")?;
            longest = longest.max(atoms.duration_field(&header, 20)?.ticks);
        }
    }
    atoms.shorten(&edit, ticks)?;
    atoms.shorten(&video, ticks)?;
    atoms.shorten(&duration, longest)?;
    drop(atoms);
    let after = tail(path, 0, end, cancel)?;
    ensure!(
        after == before,
        "Ausgabeprüfung: Sichtbare Schlussbilder weichen ab"
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::atomic::AtomicBool;

    #[test]
    fn shortens_only_duration_bytes_in_both_box_versions() -> Result<()> {
        let cancel = AtomicBool::new(false);
        for (base, wide_offset) in [(8, 8), (16, 24), (20, 28)] {
            for wide in [false, true] {
                let mut bytes = [0xaa; 40];
                bytes[0] = u8::from(wide);
                let mut file = tempfile::tempfile()?;
                file.write_all(&bytes)?;
                let mut atoms = Atoms {
                    file,
                    headers_left: MAX_HEADERS,
                    cancel: &cancel,
                };
                let field = atoms.duration_field(&(0..40), base)?;
                let offset = if wide { wide_offset } else { base as usize };
                let value = if wide { u64::from(u32::MAX) + 1 } else { 3000 };
                atoms.shorten(&field, value)?;
                if wide {
                    bytes[offset..offset + 8].copy_from_slice(&value.to_be_bytes());
                } else {
                    bytes[offset..offset + 4].copy_from_slice(&(value as u32).to_be_bytes());
                }
                assert_eq!(atoms.bytes::<40>(&(0..40), 0)?, bytes);
                assert!(atoms.duration_field(&(0..10), base).is_err());
            }
        }
        Ok(())
    }
}
