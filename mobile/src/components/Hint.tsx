import { useEffect, useState } from "react";
import { Modal, Pressable, ScrollView, Text, View, useWindowDimensions, type GestureResponderEvent, type TextStyle } from "react-native";
import Svg, { Defs, LinearGradient, Rect, Stop } from "react-native-svg";
import { T } from "@/components/ui";
import { ff } from "@/lib/fonts";
import { useTheme } from "@/lib/theme";
import { api } from "@/lib/api";
import type { Explain, HintInfo } from "@/lib/types";

/** A term (gearbox, engine, body, generation code) the reader taps to get a short plain-language explanation,
 *  in a small window next to the term, as on the site. Either `info` is given, or `slug` + `kind` load it when
 *  first opened (the catalogue cards). Without either it is plain text. */
export function Hint({ info: given, slug, kind, text, style, v = "small" }: {
  info?: HintInfo | null; slug?: string; kind?: Exclude<keyof Explain, "assists">; text: string; style?: TextStyle; v?: "h2" | "h3" | "small" | "body" | "eyebrow" | "muted";
}) {
  const [at, setAt] = useState<{ x: number; y: number; w: number; h: number } | null>(null);
  const [loaded, setLoaded] = useState<HintInfo | null | undefined>(undefined);
  const t = useTheme();
  const open = !!at;
  useEffect(() => {
    if (!open || given || loaded !== undefined || !slug || !kind) return;
    api<Explain>(`/api/cars/${encodeURIComponent(slug)}/explain`).then((e) => setLoaded(e[kind] ?? null)).catch(() => setLoaded(null));
  }, [open, given, loaded, slug, kind]);
  if (!given && !(slug && kind && loaded !== null)) return <T v={v} style={style}>{text}</T>;
  const info: HintInfo = given ?? loaded ?? { title: text, text: "Завантаження…", facts: [], label: null };
  // the window opens by the finger: under the tapped line, or above it near the bottom of the screen
  const show = (e: GestureResponderEvent) => { const { pageX, pageY } = e.nativeEvent; setAt({ x: pageX, y: pageY - 12, w: 0, h: 24 }); };
  return (
    <>
      <T v={v} onPress={show} accessibilityRole="button" accessibilityHint="Показує пояснення" suppressHighlighting
        // the site's hint term: tinted with the accent; while its window is open, a soft highlight
        style={[{ color: t.accent, borderRadius: 5 }, open && { backgroundColor: t.accentSoft }, style]}>
        {text}
      </T>
      {at && <HintPop info={info} at={at} onClose={() => setAt(null)} />}
    </>
  );
}

/** The site's hint window: a card by the term (under it, or above when there is no room), the title on a light accent
 *  band with a small accent square, the text, then the facts after a dashed line; × closes, as does a tap outside. */
function HintPop({ info, at, onClose }: { info: HintInfo; at: { x: number; y: number; w: number; h: number }; onClose: () => void }) {
  const t = useTheme();
  const { width, height } = useWindowDimensions();
  const [h, setH] = useState(0);
  const w = Math.min(330, width - 24);
  const left = Math.max(12, Math.min(at.x + at.w / 2 - w / 2, width - 12 - w));
  const below = at.y + at.h + 8, above = at.y - 8 - h;
  const room = height - 12 - below;
  const top = !h ? below : h <= room || above < 12 ? Math.max(12, Math.min(below, height - 12 - h)) : above;
  return (
    <Modal visible transparent animationType="fade" statusBarTranslucent onRequestClose={onClose}>
      <Pressable style={{ flex: 1 }} onPress={onClose} accessibilityLabel="Закрити">
        <Pressable onPress={() => null} onLayout={(e) => setH(e.nativeEvent.layout.height)} accessibilityRole="summary"
          style={{ position: "absolute", left, top, width: w, maxHeight: height - 24, opacity: h ? 1 : 0, backgroundColor: t.surface, borderRadius: 14,
            borderWidth: 1, borderColor: t.line, overflow: "hidden",
            shadowColor: "#000", shadowOpacity: 0.32, shadowRadius: 24, shadowOffset: { width: 0, height: 16 }, elevation: 14 }}>
          <ScrollView bounces={false} contentContainerStyle={{ paddingBottom: 13 }}>
            <View style={{ paddingTop: 11, paddingBottom: 9, paddingLeft: 13, paddingRight: 42, borderBottomWidth: 1, borderBottomColor: t.line, flexDirection: "row", alignItems: "center", gap: 8 }}>
              <Svg style={{ position: "absolute", left: 0, top: 0, right: 0, bottom: 0 }} width="100%" height="100%" accessible={false}>
                <Defs><LinearGradient id="hb" x1="0" y1="0" x2="0" y2="1"><Stop offset="0" stopColor={t.accent} stopOpacity={0.1} /><Stop offset="1" stopColor={t.accent} stopOpacity={0} /></LinearGradient></Defs>
                <Rect width="100%" height="100%" fill="url(#hb)" />
              </Svg>
              <View style={{ width: 7, height: 7, borderRadius: 2, backgroundColor: t.accent }} />
              <Text style={{ flex: 1, fontSize: 14.5, lineHeight: 19, color: t.ink, fontFamily: ff("display", 700) }}>{info.title}</Text>
            </View>
            <Text style={{ marginTop: 9, marginHorizontal: 13, fontSize: 13.5, lineHeight: 20, color: t.ink, fontFamily: ff("body") }}>{info.text}</Text>
            {info.facts.length > 0 && (
              <View style={{ marginTop: 9, marginHorizontal: 13, paddingTop: 9, gap: 6, borderTopWidth: 1, borderTopColor: t.line, borderStyle: "dashed" }}>
                {info.facts.map((f) => (
                  <View key={f} style={{ flexDirection: "row", gap: 9 }}>
                    <View style={{ width: 5, height: 5, borderRadius: 3, backgroundColor: t.accent, opacity: 0.65, marginTop: 7 }} />
                    <Text style={{ flex: 1, fontSize: 13, lineHeight: 19, color: t.muted, fontFamily: ff("body") }}>{f}</Text>
                  </View>
                ))}
              </View>
            )}
          </ScrollView>
          <Pressable onPress={onClose} hitSlop={10} accessibilityRole="button" accessibilityLabel="Закрити"
            style={{ position: "absolute", top: 5, right: 5, width: 30, height: 30, alignItems: "center", justifyContent: "center" }}>
            <Text style={{ fontSize: 20, lineHeight: 22, color: t.muted }}>×</Text>
          </Pressable>
        </Pressable>
      </Pressable>
    </Modal>
  );
}
