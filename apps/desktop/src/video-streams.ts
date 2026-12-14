import { bytes } from "./file-size";
import { setLocalizedText, t } from "./i18n";
import { trackName, type VideoMode, type VideoReport, type VideoSource, type VideoStreams } from "./video-settings";

const plannedActions = { copy: "Übernehmen · {0}", reencode: "Neu kodieren · {0}", omit: "Auslassen · {0}" };
const finishedActions = { copy: "Übernommen · {0}", reencode: "Neu kodiert · {0}", omit: "Ausgelassen · {0}" };
const attemptedActions = {
  copy: "Übernahme versucht · {0}", reencode: "Neukodierung versucht · {0}", omit: "Ausgelassen · {0}",
};
const reasons = {
  compatible: "Für MP4 geeignet",
  requested: "Neukodierung gewählt",
  no_audio: "Ohne Ton gewählt",
  silent_source: "Quelle ohne Tonspur",
  mkv_source: "Direkte Übernahme aus MKV noch nicht verfügbar",
  limit_exceeded: "Übernahme überschritt das Uploadlimit",
  copy_unavailable: "Direkte Übernahme nicht möglich",
};

export function showVideoStreams(
  element: HTMLElement, source: VideoSource | undefined, streams?: VideoStreams | null,
  report?: VideoReport,
) {
  element.replaceChildren();
  element.hidden = !streams || !source;
  if (!streams || !source) return;

  const actions = !report ? plannedActions : report.status === "written" ? finishedActions : attemptedActions;
  const list = document.createElement("dl");
  const audioPosition = source.audio_tracks.findIndex(track => track.index === streams.audio.index);
  for (const kind of ["video", "audio"] as const) {
    const row = document.createElement("div");
    row.dataset.stream = kind;
    const label = document.createElement("dt");
    const detail = document.createElement("dd");
    const stream = streams[kind];
    setLocalizedText(label, () => {
      if (kind === "video") return t("Videospur");
      return audioPosition < 0 ? t("Tonspur") : trackName(source.audio_tracks[audioPosition], audioPosition);
    });
    setLocalizedText(detail, () => t(actions[stream.action], t(reasons[stream.reason])));
    row.append(label, detail);
    list.append(row);
  }
  element.append(list);

  const otherTracks = source.audio_tracks.flatMap((track, position) =>
    position === audioPosition ? [] : [{ track, position }]);
  if (otherTracks.length || source.omitted_streams.length) {
    const details = document.createElement("details");
    const summary = document.createElement("summary");
    setLocalizedText(summary, () => t("Weitere ausgelassene Spuren"));
    const omitted = document.createElement("p");
    setLocalizedText(omitted, () => [
      ...otherTracks.map(({ track, position }) => trackName(track, position)),
      ...source.omitted_streams,
    ].join(", "));
    details.append(summary, omitted);
    element.append(details);
  }

  if (report?.mode === "copy_if_possible" && report.copy_bytes != null &&
      (report.streams?.video.reason === "limit_exceeded" || report.streams?.audio.reason === "limit_exceeded")) {
    const copyBytes = report.copy_bytes;
    const copy = document.createElement("p");
    copy.className = "video-note";
    setLocalizedText(copy, () => report.max_bytes == null ? t("Kopierversuch {0}.", bytes(copyBytes))
      : t("Kopierversuch {0} · Uploadlimit {1}.", bytes(copyBytes), bytes(report.max_bytes)));
    element.append(copy);
  }
}

export function videoFallbackNote(mode: VideoMode, streams: VideoStreams | undefined, maxBytes: number | null) {
  return mode === "copy_if_possible" && streams?.video.action === "copy" && maxBytes != null
    ? t(" Bei Überschreitung des Limits darf neu kodiert werden.") : "";
}

export function videoLimitMessage(report: VideoReport | null, requested: number | null) {
  const maxBytes = report?.max_bytes ?? requested;
  const copyBytes = report?.copy_bytes;
  const smallest = report?.smallest_tested_bytes;
  return t("Uploadlimit") + (maxBytes == null ? "" : t(" von ") + bytes(maxBytes)) +
    t(" verfehlt. Es wurde keine Datei gespeichert.") +
    (report?.mode === "copy_only" && copyBytes != null ? t(" Die Übernahme ergab {0}.", bytes(copyBytes))
      : smallest == null ? "" : t(" Die kleinste getestete Datei hatte ") + bytes(smallest) + ".");
}
