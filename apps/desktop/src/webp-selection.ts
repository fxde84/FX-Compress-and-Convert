import { bytes } from "./file-size";
import { t } from "./i18n";

export const maxLosslessWebp = "webp_max_lossless";
export const maxLosslessWebpLabel = "Maximal verlustfrei";

export interface WebpSelection {
  reason: string;
  saved_vs_thorough_bytes: number;
}

export function webpSelectionText({ reason, saved_vs_thorough_bytes }: WebpSelection) {
  switch (reason) {
    case "existing_lossy_bitstream":
      return t("Bereits verlustbehaftetes WebP · Bilddaten übernommen");
    case "no_savings":
      return t("Keine kleinere Datei gefunden · Bilddaten beibehalten");
    case "tie_prefer_thorough":
      return t("Gleich groß · Gründlich beibehalten");
    case "smallest_verified":
      return saved_vs_thorough_bytes > 0
        ? t("Zwei Einstellungen geprüft · {0} kleiner als Gründlich", bytes(saved_vs_thorough_bytes))
        : t("Zwei Einstellungen geprüft · Keine zusätzliche Ersparnis");
    default:
      return "";
  }
}
