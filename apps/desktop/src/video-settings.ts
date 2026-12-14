import { bindLanguage, setLocalizedText, t } from "./i18n";
interface AudioTrack {
  index: number;
  codec: string;
  language: string | null;
  title: string | null;
}
export interface VideoSource {
  path: string;
  input_bytes: number;
  width: number;
  height: number;
  frame_rate: string;
  duration_seconds: number;
  audio_tracks: AudioTrack[];
  omitted_streams: string[];
}
export type VideoMode = "reencode" | "copy_only" | "copy_if_possible";
type StreamAction = "copy" | "reencode" | "omit";
type StreamReason = "compatible" | "requested" | "no_audio" | "silent_source" |
  "mkv_source" | "limit_exceeded" | "copy_unavailable";

interface VideoStream {
  index: number | null;
  action: StreamAction;
  reason: StreamReason;
}

export interface VideoStreams {
  video: VideoStream;
  audio: VideoStream;
}

export interface VideoReport {
  status: "written" | "cancelled" | "skipped_existing" | "byte_limit_unmet";
  mode: VideoMode;
  streams?: VideoStreams | null;
  copy_bytes?: number | null;
  max_bytes?: number | null;
  smallest_tested_bytes?: number | null;
  input_bytes: number;
  output_bytes: number | null;
  saved_bytes: number | null;
  saved_percent: number | null;
  destination: string;
}

export const profiles = {
  mp4: { name: "MP4", video: "H.264", audio: "AAC" },
  webm: { name: "WebM", video: "VP9", audio: "Opus" },
};

// Return null for an unlimited export and undefined for an invalid MB entry.
export function uploadBytes(input: string): number | null | undefined {
  const value = input.trim();
  if (!value) return null;
  if (!/^(?:\d+(?:[.,]\d{1,6})?|[.,]\d{1,6})$/.test(value)) return undefined;
  const [whole, fraction = ""] = value.split(/[.,]/);
  const count = Number(whole + fraction.padEnd(6, "0"));
  return Number.isSafeInteger(count) && count > 0 ? count : undefined;
}

export function trackName(track: AudioTrack, position: number) {
  return [
    t("Tonspur ") + (position + 1), track.title,
    track.language === "und" ? null : track.language, track.codec.toUpperCase(),
  ].filter(Boolean).join(" · ");
}

export const noAudioValue = "no-audio";

export function audioSelection(value: string) {
  const noAudio = value === noAudioValue;
  return { audioStreamIndex: value && !noAudio ? Number(value) : null, noAudio };
}

export function updateVideoMode(select: HTMLSelectElement, profile: string, hint: HTMLElement) {
  const mode = select.value as VideoMode;
  const webm = profile === "webm";
  const invalid = webm && mode !== "reencode";
  for (const option of select.options) {
    option.disabled = webm && option.value !== "reencode" && option.value !== mode;
  }
  select.setAttribute("aria-invalid", String(invalid));
  hint.toggleAttribute("data-error", invalid);
  hint.hidden = mode === "reencode";
  setLocalizedText(hint, () => {
    if (invalid) return t("Für WebM bitte „Neu kodieren“ wählen.");
    return mode === "copy_only"
      ? t("Übernimmt geeignete Spuren in MP4. Überschreitet die Datei das Uploadlimit, wird sie nicht gespeichert.")
      : t("Darf neu kodieren, wenn die direkte Übernahme nicht möglich ist oder die Datei das Uploadlimit überschreitet.");
  });
  return invalid;
}

export function durationLabel(seconds: number) {
  const whole = Math.floor(seconds);
  const hours = Math.floor(whole / 3600);
  const minutes = Math.floor((whole % 3600) / 60);
  return (hours ? hours + ":" + String(minutes).padStart(2, "0") : String(minutes))
    + ":" + String(whole % 60).padStart(2, "0");
}

function updateTrackTitle(this: HTMLSelectElement) {
  this.title = this.selectedOptions[0]?.textContent ?? "";
}

export function fillAudioTracks(track: HTMLSelectElement, source: VideoSource, previousTrack?: string) {
  track.replaceChildren();
  for (const [position, item] of source.audio_tracks.entries()) {
    const option = new Option("", String(item.index));
    setLocalizedText(option, () => trackName(item, position));
    option.disabled = item.codec !== "aac";
    track.add(option);
  }
  const trackCount = source.audio_tracks.length;
  if (trackCount !== 1 || track.options[0].disabled) {
    const prompt = new Option("", "", true, true);
    setLocalizedText(prompt, () => trackCount ? t("Tonspur wählen …") : t("Quelle ohne Tonspur"));
    track.add(prompt, 0);
  }
  if (trackCount) {
    const noAudio = new Option("", noAudioValue);
    setLocalizedText(noAudio, () => t("Ohne Ton"));
    track.add(noAudio);
  }
  track.disabled = !trackCount;
  if (previousTrack !== undefined && Array.from(track.options).some(option => option.value === previousTrack && !option.disabled)) {
    track.value = previousTrack;
  }
  track.addEventListener("change", updateTrackTitle);
  bindLanguage(track, () => updateTrackTitle.call(track));
}

export function showAudioTrackHint(element: HTMLElement, source: VideoSource) {
  element.hidden = !source.audio_tracks.length || source.audio_tracks.some(track => track.codec === "aac");
  setLocalizedText(element, () => t("Für Ton ist eine AAC-Spur erforderlich. Du kannst „Ohne Ton“ wählen."));
}
