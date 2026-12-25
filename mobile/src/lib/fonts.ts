import { useFonts } from "expo-font";
import { Exo2_600SemiBold } from "@expo-google-fonts/exo-2/600SemiBold";
import { Exo2_700Bold } from "@expo-google-fonts/exo-2/700Bold";
import { Exo2_800ExtraBold } from "@expo-google-fonts/exo-2/800ExtraBold";
import { IBMPlexSans_400Regular } from "@expo-google-fonts/ibm-plex-sans/400Regular";
import { IBMPlexSans_500Medium } from "@expo-google-fonts/ibm-plex-sans/500Medium";
import { IBMPlexSans_600SemiBold } from "@expo-google-fonts/ibm-plex-sans/600SemiBold";
import { IBMPlexSans_700Bold } from "@expo-google-fonts/ibm-plex-sans/700Bold";
import { IBMPlexMono_400Regular } from "@expo-google-fonts/ibm-plex-mono/400Regular";
import { IBMPlexMono_500Medium } from "@expo-google-fonts/ibm-plex-mono/500Medium";

/** The site's type: Exo 2 for headings and figures, IBM Plex Sans for text, IBM Plex Mono for labels and codes.
 *  A family per weight, so bold text never falls back to a faked weight. */
export const FONTS = {
  Exo2_600SemiBold, Exo2_700Bold, Exo2_800ExtraBold,
  IBMPlexSans_400Regular, IBMPlexSans_500Medium, IBMPlexSans_600SemiBold, IBMPlexSans_700Bold,
  IBMPlexMono_400Regular, IBMPlexMono_500Medium,
};
/** true once the fonts are ready, or if they could not load (the text then shows in the system font) */
export const useAppFonts = () => { const [loaded, error] = useFonts(FONTS); return loaded || !!error; };

export type FontKind = "display" | "body" | "mono";
/** The family for a kind of text at a weight ("400"…"900"). */
export function ff(kind: FontKind, weight?: string | number): string {
  const w = Number(weight ?? (kind === "display" ? 700 : 400)) || 400;
  if (kind === "display") return w >= 800 ? "Exo2_800ExtraBold" : w >= 700 ? "Exo2_700Bold" : "Exo2_600SemiBold";
  if (kind === "mono") return w >= 500 ? "IBMPlexMono_500Medium" : "IBMPlexMono_400Regular";
  return w >= 700 ? "IBMPlexSans_700Bold" : w >= 600 ? "IBMPlexSans_600SemiBold" : w >= 500 ? "IBMPlexSans_500Medium" : "IBMPlexSans_400Regular";
}
