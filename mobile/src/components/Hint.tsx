import { useState } from "react";
import { Modal, Pressable, ScrollView, View, type TextStyle } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { T } from "@/components/ui";
import { useTheme } from "@/lib/theme";
import type { HintInfo } from "@/lib/types";

/** A term (gearbox, engine, body, generation code) the reader taps to get a short plain-language explanation,
 *  shown in a sheet at the bottom of the screen. Without `info` it is plain text. */
export function Hint({ info, text, style, v = "small" }: { info?: HintInfo | null; text: string; style?: TextStyle; v?: "h2" | "h3" | "small" | "body" | "eyebrow" | "muted" }) {
  const [open, setOpen] = useState(false);
  const t = useTheme();
  const insets = useSafeAreaInsets();
  if (!info) return <T v={v} style={style}>{text}</T>;
  return (
    <>
      <T v={v} onPress={() => setOpen(true)} accessibilityRole="button" accessibilityHint="Показує пояснення"
        style={[style, { textDecorationLine: "underline", textDecorationStyle: "dotted", textDecorationColor: t.muted }]}>
        {text} <T v={v} style={{ color: t.accent, fontWeight: "700" }}>ⓘ</T>
      </T>
      <Modal visible={open} transparent animationType="fade" onRequestClose={() => setOpen(false)}>
        <Pressable style={{ flex: 1, backgroundColor: "rgba(0,0,0,.35)", justifyContent: "flex-end" }} onPress={() => setOpen(false)} accessibilityLabel="Закрити">
          <Pressable onPress={() => null} style={{ backgroundColor: t.surface, borderTopLeftRadius: 16, borderTopRightRadius: 16, maxHeight: "75%", paddingBottom: insets.bottom + 12 }}>
            <ScrollView contentContainerStyle={{ padding: 18, gap: 8 }}>
              <View style={{ flexDirection: "row", alignItems: "flex-start", gap: 8 }}>
                <T v="h3" style={{ flex: 1 }}>{info.title}</T>
                <Pressable onPress={() => setOpen(false)} hitSlop={12} accessibilityRole="button" accessibilityLabel="Закрити">
                  <T style={{ fontSize: 22, color: t.muted }}>×</T>
                </Pressable>
              </View>
              <T>{info.text}</T>
              {info.facts.map((f) => <T key={f} v="muted">• {f}</T>)}
            </ScrollView>
          </Pressable>
        </Pressable>
      </Modal>
    </>
  );
}
