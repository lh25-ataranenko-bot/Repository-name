import { useEffect, useState } from "react";
import { Modal, Pressable, ScrollView, View, type TextStyle } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { T } from "@/components/ui";
import { useTheme } from "@/lib/theme";
import { api } from "@/lib/api";
import type { Explain, HintInfo } from "@/lib/types";

/** A term (gearbox, engine, body, generation code) the reader taps to get a short plain-language explanation,
 *  shown in a sheet at the bottom of the screen. Either `info` is given, or `slug` + `kind` load it when first
 *  opened (the catalogue cards). Without either it is plain text. */
export function Hint({ info: given, slug, kind, text, style, v = "small" }: {
  info?: HintInfo | null; slug?: string; kind?: Exclude<keyof Explain, "assists">; text: string; style?: TextStyle; v?: "h2" | "h3" | "small" | "body" | "eyebrow" | "muted";
}) {
  const [open, setOpen] = useState(false);
  const [loaded, setLoaded] = useState<HintInfo | null | undefined>(undefined);
  const t = useTheme();
  const insets = useSafeAreaInsets();
  useEffect(() => {
    if (!open || given || loaded !== undefined || !slug || !kind) return;
    api<Explain>(`/api/cars/${encodeURIComponent(slug)}/explain`).then((e) => setLoaded(e[kind] ?? null)).catch(() => setLoaded(null));
  }, [open, given, loaded, slug, kind]);
  if (!given && !(slug && kind && loaded !== null)) return <T v={v} style={style}>{text}</T>;
  const info: HintInfo = given ?? loaded ?? { title: text, text: "Завантаження…", facts: [], label: null };
  return (
    <>
      <T v={v} onPress={() => setOpen(true)} accessibilityRole="button" accessibilityHint="Показує пояснення"
        suppressHighlighting style={[{ color: t.accent }, style]}>
        {text}
      </T>
      <Modal visible={open} transparent animationType="fade" onRequestClose={() => setOpen(false)}>
        <Pressable style={{ flex: 1, backgroundColor: "rgba(0,0,0,.35)", justifyContent: "flex-end" }} onPress={() => setOpen(false)} accessibilityLabel="Закрити">
          <Pressable onPress={() => null} style={{ backgroundColor: t.surface, borderTopLeftRadius: 16, borderTopRightRadius: 16, maxHeight: "75%", paddingBottom: insets.bottom + 12 }}>
            <View style={{ alignSelf: "center", width: 36, height: 4, borderRadius: 2, backgroundColor: t.line, marginTop: 8 }} />
            <ScrollView contentContainerStyle={{ padding: 18, paddingTop: 12, gap: 10 }}>
              <View style={{ flexDirection: "row", alignItems: "center", gap: 10, paddingBottom: 10, borderBottomWidth: 1, borderBottomColor: t.line }}>
                <View style={{ width: 8, height: 8, borderRadius: 2, backgroundColor: t.accent }} />
                <T v="h3" style={{ flex: 1 }}>{info.title}</T>
                <Pressable onPress={() => setOpen(false)} hitSlop={12} accessibilityRole="button" accessibilityLabel="Закрити">
                  <T style={{ fontSize: 22, color: t.muted }}>×</T>
                </Pressable>
              </View>
              <T>{info.text}</T>
              {info.facts.length > 0 && (
                <View style={{ gap: 6, paddingTop: 10, borderTopWidth: 1, borderTopColor: t.line, borderStyle: "dashed" }}>
                  {info.facts.map((f) => (
                    <View key={f} style={{ flexDirection: "row", gap: 9 }}>
                      <View style={{ width: 5, height: 5, borderRadius: 3, backgroundColor: t.accent, opacity: 0.65, marginTop: 8 }} />
                      <T v="muted" style={{ flex: 1 }}>{f}</T>
                    </View>
                  ))}
                </View>
              )}
            </ScrollView>
          </Pressable>
        </Pressable>
      </Modal>
    </>
  );
}
