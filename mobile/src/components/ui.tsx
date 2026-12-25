import { createContext, useCallback, useContext, useRef, useState, type ReactNode } from "react";
import { Bubble, ToTop, usePeek, useToTop } from "./Touch";
import {
  ActivityIndicator, Modal, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput, View, useWindowDimensions, type ScrollViewInstance,
  type PressableProps, type TextInputProps, type TextProps, type ViewProps,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import Svg, { Circle, Defs, Ellipse, G, Image as SvgImage, LinearGradient, Path, RadialGradient, Rect, Stop, Text as SvgText } from "react-native-svg";
import { API_BASE } from "@/lib/api";
import { ART, ART_THEME, carArt, type ArtShape, type CarPicture } from "@/lib/carArt";
import { catsFor } from "@/lib/format";
import { ff, type FontKind } from "@/lib/fonts";
import { useStore } from "@/lib/store";
import { seriesColor, useIsDark, useTheme } from "@/lib/theme";
import type { Scores } from "@/lib/types";

/* ---------- text ---------- */
type Variant = "display" | "h1" | "h2" | "h3" | "lead" | "body" | "small" | "muted" | "label" | "eyebrow" | "num" | "mono";
/** Text in the site's type: headings and figures in Exo 2, text in IBM Plex Sans, labels in IBM Plex Mono.
 *  A fontWeight in `style` picks the family of that weight, a fontFamily in `style` wins. */
export function T({ v = "body", style, ...p }: TextProps & { v?: Variant }) {
  const t = useTheme();
  const base = {
    display: { fontSize: 28, fontWeight: "800" as const, color: t.ink, lineHeight: 32 },
    h1: { fontSize: 26, fontWeight: "800" as const, color: t.ink, lineHeight: 30 },
    h2: { fontSize: 21, fontWeight: "700" as const, color: t.ink, lineHeight: 26 },
    h3: { fontSize: 16, fontWeight: "700" as const, color: t.ink, lineHeight: 20 },
    lead: { fontSize: 16.5, color: t.muted, lineHeight: 25 },
    body: { fontSize: 15, color: t.ink, lineHeight: 22 },
    small: { fontSize: 13, color: t.ink, lineHeight: 18 },
    muted: { fontSize: 13, color: t.muted, lineHeight: 19 },
    label: { fontSize: 12, color: t.muted, fontWeight: "500" as const },
    eyebrow: { fontSize: 12, color: t.muted, letterSpacing: 1.1, textTransform: "uppercase" as const, lineHeight: 18 },
    num: { fontSize: 22, fontWeight: "800" as const, color: t.ink, fontVariant: ["tabular-nums" as const] },
    mono: { fontSize: 12, color: t.muted },
  }[v];
  const kind: FontKind = v === "display" || v === "h1" || v === "h2" || v === "h3" || v === "num" ? "display" : v === "eyebrow" || v === "mono" ? "mono" : "body";
  const flat = StyleSheet.flatten([base, style]) ?? {};
  const { fontWeight, ...rest } = flat as { fontWeight?: string | number };
  return <Text {...p} style={[{ fontFamily: ff(kind, fontWeight ?? base.fontWeight) }, rest]} />;
}

/** The heading of a section, as on the site: a small label in capitals, a large title and a lead line. */
export function PageHead({ eyebrow, title, lead, children }: { eyebrow?: string; title: string; lead?: string; children?: ReactNode }) {
  return (
    <View style={{ gap: 8 }}>
      {eyebrow ? <T v="eyebrow">{eyebrow}</T> : null}
      <T v="display" accessibilityRole="header">{title}</T>
      {lead ? <T v="lead">{lead}</T> : null}
      {children}
    </View>
  );
}

/** The site's glass pill: frosted fill, light rim, soft shadow. */
export function glassStyle(t: ReturnType<typeof useTheme>, on = false) {
  return {
    // the rim catches the light on top, as the site's glass: it reads as a raised button you can press
    backgroundColor: on ? t.glassOn : t.glass, borderColor: t.glassRim, borderTopColor: t.glassTop, borderWidth: 1.5, borderRadius: 999,
    shadowColor: "#000", shadowOpacity: t.glassShadow, shadowRadius: 12, shadowOffset: { width: 0, height: 6 }, elevation: 3,
  } as const;
}

/* ---------- layout ---------- */
export function Screen({ children, refresh }: { children: ReactNode; refresh?: ReactNode }) {
  const t = useTheme();
  const list = useRef<ScrollViewInstance>(null);
  const top = useToTop();
  return (
    <View style={{ flex: 1, backgroundColor: t.bg }}>
      <ScrollView ref={list} style={{ backgroundColor: t.bg }} contentContainerStyle={{ padding: 16, gap: 16, paddingBottom: 96 }} keyboardShouldPersistTaps="handled"
        onScroll={top.onScroll} scrollEventThrottle={100}>
        {refresh}
        {children}
      </ScrollView>
      <ToTop show={top.show} onPress={() => list.current?.scrollTo({ y: 0, animated: true })} />
    </View>
  );
}

export function Card({ style, ...p }: ViewProps) {
  const t = useTheme();
  return <View {...p} style={[{ backgroundColor: t.surface, borderColor: t.line, borderWidth: StyleSheet.hairlineWidth, borderRadius: 12, padding: 14, gap: 10 }, style]} />;
}

export function Row({ style, ...p }: ViewProps) {
  return <View {...p} style={[{ flexDirection: "row", alignItems: "center", gap: 8, flexWrap: "wrap" }, style]} />;
}

/* ---------- controls ---------- */
/** Holding a button shows what it does, with "Press" (the site does the same). */
function holdPeek(peek: ReturnType<typeof usePeek>, title: string, text: string, press?: PressableProps["onPress"]) {
  return press ? () => peek({ kicker: "Кнопка", title, text, actions: [{ label: "Натиснути", icon: "✓", run: () => press(undefined as never) }] }) : undefined;
}

export function Button({ title, kind = "default", small, check, style, ...p }: PressableProps & { title: string; kind?: "default" | "primary" | "ghost"; small?: boolean; check?: boolean }) {
  const t = useTheme();
  const peek = usePeek();
  const fg = kind === "primary" ? "#FFFFFF" : kind === "ghost" ? t.muted : t.ink;
  return (
    <Bubble
      accessibilityRole="button"
      {...p}
      onLongPress={p.onLongPress ?? (p.disabled ? undefined : holdPeek(peek, title, p.accessibilityHint ?? "Виконує цю дію.", p.onPress))}
      // the site's buttons: glass capsules; the main action a blue capsule; ghost is a plain link-like button
      style={[
        kind === "primary" ? { backgroundColor: "#2C62EE", borderColor: "rgba(255,255,255,0.45)", borderWidth: 1.5, borderRadius: 999,
          shadowColor: "#1E50DC", shadowOpacity: 0.28, shadowRadius: 11, shadowOffset: { width: 0, height: 8 }, elevation: 4 }
          : kind === "ghost" ? { backgroundColor: "transparent", borderColor: "transparent", borderWidth: 1, borderRadius: 999 } : glassStyle(t),
        { minHeight: small ? 36 : 46, paddingVertical: small ? 6 : 10, paddingHorizontal: small ? 14 : 20, alignItems: "center", justifyContent: "center", opacity: p.disabled ? 0.45 : 1 },
        style as object]}
    >
      <View style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
        {check && <CheckIcon color={fg} size={small ? 15 : 16} />}
        <Text numberOfLines={1} adjustsFontSizeToFit style={{ color: fg, fontFamily: ff("body", 600), fontSize: small ? 13.5 : 15.5, flexShrink: 1 }}>{title}</Text>
      </View>
    </Bubble>
  );
}

export function Chip({ label, on, onPress }: { label: string; on?: boolean; onPress?: () => void }) {
  const t = useTheme();
  const peek = usePeek();
  return (
    <Bubble accessibilityRole="button" accessibilityState={{ selected: !!on }} onPress={onPress} swell={1.12}
      onLongPress={holdPeek(peek, label.replace(/\s+×$/, ""), on ? "Зараз вибрано. Натисніть, щоб змінити." : "Вибирає цей варіант.", onPress)}
      // the site's chips: a small glass pill; the chosen one tinted with the accent
      style={{ paddingVertical: 7, paddingHorizontal: 13, borderRadius: 999, borderWidth: 1.5, borderColor: on ? t.accent : t.glassRim, borderTopColor: on ? t.accent : t.glassTop,
        backgroundColor: on ? t.accentSoft : t.glass,
        shadowColor: "#000", shadowOpacity: t.glassShadow * 0.8, shadowRadius: 6, shadowOffset: { width: 0, height: 3 }, elevation: 2 }}>
      <Text style={{ color: on ? t.accent : t.ink, fontSize: 13, fontFamily: ff("body", on ? 600 : 500) }}>{label}</Text>
    </Bubble>
  );
}

/** The site's segmented switch (market, currency, years): a glass track, the chosen option a brighter raised pill. */
export function Seg<K extends string>({ options, value, onChange, label }: { options: readonly (readonly [K, string])[]; value: K; onChange: (k: K) => void; label?: string }) {
  const t = useTheme();
  const peek = usePeek();
  return (
    <View accessibilityRole="radiogroup" accessibilityLabel={label}
      style={{ flexDirection: "row", alignSelf: "flex-start", padding: 3, gap: 2, borderRadius: 999, backgroundColor: t.track, borderWidth: 1, borderColor: t.line }}>
      {options.map(([k, l]) => {
        const on = k === value;
        return (
          <Bubble key={k} onPress={() => onChange(k)} swell={1.12} accessibilityRole="radio" accessibilityState={{ checked: on }}
            onLongPress={holdPeek(peek, label ? `${label}: ${l}` : l, on ? "Зараз вибрано." : "Вибирає цей варіант.", () => onChange(k))}
            style={[{ minHeight: 34, paddingHorizontal: 13, borderRadius: 999, justifyContent: "center", borderWidth: 1.5, borderColor: "transparent" },
              on && { backgroundColor: t.glassOn, borderColor: t.glassRim, borderTopColor: t.glassTop, shadowColor: "#000", shadowOpacity: t.glassShadow + 0.02, shadowRadius: 5, shadowOffset: { width: 0, height: 3 }, elevation: 2 }]}>
            <Text style={{ fontSize: 13, color: t.ink, fontFamily: ff("body", on ? 600 : 400) }}>{l}</Text>
          </Bubble>
        );
      })}
    </View>
  );
}

/** Style for a Field placed in a Row next to others: without a basis each input takes the whole line. */
export const inRow = { flexBasis: "40%" } as const;

export function Field({ label, style, ...p }: TextInputProps & { label: string }) {
  const t = useTheme();
  return (
    <View style={[{ gap: 4, flexGrow: 1, minWidth: 140 }, style as object]}>
      <T v="label">{label}</T>
      <TextInput placeholderTextColor={t.muted} accessibilityLabel={label} {...p}
        style={{ borderWidth: 1, borderColor: t.line, borderRadius: 8, paddingHorizontal: 14, paddingVertical: 11, color: t.ink, backgroundColor: t.surface, fontSize: 16, fontFamily: ff("body") }} />
    </View>
  );
}

/** The site's drop-down field (Кузов, Паливо, Призначення…): a field with the chosen value and ▾;
 *  tapping it opens the list, the chosen entry marked with ✓. */
export function Select<K extends string>({ label, value, options, onChange, style }: {
  label: string; value: K; options: readonly (readonly [K, string])[]; onChange: (k: K) => void; style?: object;
}) {
  const t = useTheme();
  const { width } = useWindowDimensions();
  const [open, setOpen] = useState(false);
  const cur = options.find(([k]) => k === value)?.[1] ?? "—";
  return (
    <View style={[{ gap: 4, flexGrow: 1, minWidth: 140 }, style]}>
      <T v="label">{label}</T>
      <Bubble onPress={() => setOpen(true)} swell={1.03} accessibilityRole="button" accessibilityLabel={`${label}: ${cur}`} accessibilityHint="Відкриває список"
        style={{ flexDirection: "row", alignItems: "center", gap: 8, borderWidth: 1, borderColor: t.line, borderRadius: 8, paddingHorizontal: 14, paddingVertical: 11,
          backgroundColor: t.surface, shadowColor: "#000", shadowOpacity: t.glassShadow * 0.5, shadowRadius: 4, shadowOffset: { width: 0, height: 2 }, elevation: 1 }}>
        <Text numberOfLines={1} style={{ flex: 1, fontSize: 16, color: t.ink, fontFamily: ff("body") }}>{cur}</Text>
        <Svg width={12} height={12} viewBox="0 0 12 12" accessible={false}><Path d="M2 4.5 6 8.5 10 4.5" stroke={t.muted} strokeWidth={1.8} fill="none" strokeLinecap="round" strokeLinejoin="round" /></Svg>
      </Bubble>
      <Modal visible={open} transparent animationType="fade" statusBarTranslucent onRequestClose={() => setOpen(false)}>
        <Pressable onPress={() => setOpen(false)} accessibilityLabel="Закрити"
          style={[{ flex: 1, backgroundColor: "rgba(0,0,0,.28)", alignItems: "center", justifyContent: "center", padding: 24 }, BLUR]}>
          <Pressable onPress={() => null} accessible={false}
            style={{ width: Math.min(300, width - 48), maxHeight: "72%", borderRadius: 16, overflow: "hidden", backgroundColor: t.surface, borderWidth: 1, borderColor: t.line,
              shadowColor: "#000", shadowOpacity: 0.22, shadowRadius: 18, shadowOffset: { width: 0, height: 10 }, elevation: 12 }}>
            <Text style={{ paddingHorizontal: 16, paddingTop: 13, paddingBottom: 9, fontSize: 12, letterSpacing: 0.5, color: t.muted, fontFamily: ff("body", 600) }}>{label}</Text>
            <ScrollView bounces={false}>
              {options.map(([k, l]) => {
                const on = k === value;
                return (
                  <Pressable key={k} accessibilityRole="radio" accessibilityState={{ checked: on }} onPress={() => { setOpen(false); onChange(k); }}
                    style={({ pressed }) => ({ flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 12, paddingVertical: 13, paddingHorizontal: 16,
                      borderTopWidth: 1, borderTopColor: t.line, backgroundColor: pressed ? t.surface2 : on ? t.accentSoft : t.surface })}>
                    <Text style={{ fontSize: 16, color: on ? t.accent : t.ink, fontFamily: ff("body", on ? 600 : 400), flexShrink: 1 }}>{l}</Text>
                    {on && <Text style={{ fontSize: 16, color: t.accent }} accessible={false}>✓</Text>}
                  </Pressable>
                );
              })}
            </ScrollView>
          </Pressable>
        </Pressable>
      </Modal>
    </View>
  );
}

/** the site's frosted backdrop behind windows (the browser blurs it; on the phone it is a plain dim) */
export const BLUR = (Platform.OS === "web" ? { backdropFilter: "blur(10px)", WebkitBackdropFilter: "blur(10px)" } : {}) as object;

export function Pill({ text, tone = "plain" }: { text: string; tone?: "good" | "warn" | "bad" | "info" | "plain" }) {
  const t = useTheme();
  const c = { good: [t.goodSoft, t.good], warn: [t.warnSoft, t.warn], bad: [t.badSoft, t.bad], info: [t.accentSoft, t.accent], plain: [t.surface2, t.muted] }[tone];
  return <Text style={{ backgroundColor: c[0], color: c[1], fontSize: 12, fontFamily: ff("body", 700), paddingHorizontal: 8, paddingVertical: 2, borderRadius: 999, overflow: "hidden", alignSelf: "flex-start" }}>{text}</Text>;
}

export function Notice({ children, tone = "warn" }: { children: ReactNode; tone?: "warn" | "info" }) {
  const t = useTheme();
  return (
    <View style={{ borderLeftWidth: 3, borderLeftColor: tone === "warn" ? t.warn : t.accent, backgroundColor: tone === "warn" ? t.warnSoft : t.accentSoft, padding: 12, borderTopRightRadius: 8, borderBottomRightRadius: 8 }}>
      <T v="small">{children}</T>
    </View>
  );
}

export function Loading({ error }: { error?: string | null }) {
  const t = useTheme();
  return error ? <T style={{ color: t.bad }}>{error}</T> : <ActivityIndicator color={t.accent} style={{ marginVertical: 24 }} />;
}

/** a missing figure: a quiet dash, as on the site */
export const ND = "—";

/* ---------- charts ---------- */
export function Bar({ value, color, height = 8 }: { value: number | null; color?: string; height?: number }) {
  const t = useTheme();
  return (
    <View style={{ height, backgroundColor: t.surface2, borderRadius: 4, overflow: "hidden", flex: 1 }}>
      {value != null && <View style={{ width: `${Math.max(0, Math.min(100, value))}%`, height: "100%", backgroundColor: color ?? t.accent, borderRadius: 4 }} />}
    </View>
  );
}

export function ScoreBars({ series }: { series: Scores[] }) {
  const t = useTheme();
  const { showPrices } = useStore();
  return (
    <View style={{ gap: 10 }}>
      {catsFor(showPrices).map(([k, label]) => (
        <View key={k} style={{ gap: 4 }}>
          <T v="small">{label}</T>
          {series.map((s, i) => (
            <Row key={i} style={{ flexWrap: "nowrap" }}>
              <Bar value={s[k]} color={series.length > 1 ? seriesColor(t, i) : t.accent} height={10} />
              <T v="small" style={{ width: 30, textAlign: "right", fontWeight: "700" }}>{s[k] ?? "—"}</T>
            </Row>
          ))}
        </View>
      ))}
    </View>
  );
}

function drawArt(s: ArtShape, i: number): ReactNode {
  switch (s.t) {
    case "rect": return <Rect key={i} x={s.x} y={s.y} width={s.w} height={s.h} rx={s.r} fill={s.fill} opacity={s.op} stroke={s.stroke} strokeWidth={s.sw} />;
    case "circle": return <Circle key={i} cx={s.cx} cy={s.cy} r={s.r} fill={s.fill} />;
    case "ellipse": return <Ellipse key={i} cx={s.cx} cy={s.cy} rx={s.rx} ry={s.ry} fill={s.fill} />;
    case "image": return <SvgImage key={i} x={s.x} y={s.y} width={s.w} height={s.h} href={{ uri: s.href }} opacity={s.op} preserveAspectRatio="xMidYMid meet" />;
    case "text": return <SvgText key={i} x={s.x} y={s.y} textAnchor="middle" fontSize={s.size} fontWeight={s.weight} letterSpacing={s.spacing} fill={s.fill} opacity={s.op}>{s.text}</SvgText>;
    case "group": return <G key={i} transform={s.transform}>{s.children.map(drawArt)}</G>;
  }
}

/** The AutoWise picture of a car without a licensed photo: its body type, the make's emblem and the model on the plate. */
export function CarArt({ body, brand, model, logo, logoDark, width = 120, car }: { body: string; brand: string; model: string; logo?: string | null; logoDark?: string | null; width?: number; car?: CarPicture | null }) {
  const theme = useIsDark() ? "dark" : "light";
  const p = ART_THEME[theme];
  return (
    <Svg width={width} height={(width * ART.h) / ART.w} viewBox={`0 0 ${ART.w} ${ART.h}`} accessibilityLabel={`${brand} ${model}`}>
      <Defs>
        <LinearGradient id="artbg" x1="0" y1="0" x2="0" y2="1">
          <Stop offset="0" stopColor={p.bg[0]} /><Stop offset="0.65" stopColor={p.bg[1]} /><Stop offset="1" stopColor={p.bg[2]} />
        </LinearGradient>
        <RadialGradient id="arthalo" cx="0.5" cy="0.45" r="0.55">
          <Stop offset="0" stopColor="#ffffff" stopOpacity={p.halo} /><Stop offset="1" stopColor="#ffffff" stopOpacity={0} />
        </RadialGradient>
        <RadialGradient id="artshadow" cx="0.5" cy="0.5" r="0.5">
          <Stop offset="0" stopColor="#000000" stopOpacity={0.42} /><Stop offset="1" stopColor="#000000" stopOpacity={0} />
        </RadialGradient>
      </Defs>
      {carArt({ body, brand, model, logo, logoDark, base: API_BASE, ink: p.ink, theme, car }).map(drawArt)}
    </Svg>
  );
}

/* ---------- toast ---------- */
const ToastCtx = createContext<(msg: string) => void>(() => {});
export function ToastProvider({ children }: { children: ReactNode }) {
  const t = useTheme();
  const insets = useSafeAreaInsets();
  const [msg, setMsg] = useState<string | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const show = useCallback((m: string) => {
    setMsg(m);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setMsg(null), 2400);
  }, []);
  return (
    <ToastCtx.Provider value={show}>
      {children}
      {msg && (
        <View pointerEvents="none" style={{ position: "absolute", left: 16, right: 16, bottom: insets.bottom + 70, alignItems: "center" }}>
          <Text accessibilityLiveRegion="polite" style={{ backgroundColor: t.ink, color: t.bg, paddingHorizontal: 14, paddingVertical: 10, borderRadius: 8, overflow: "hidden", fontSize: 14, fontFamily: ff("body") }}>{msg}</Text>
        </View>
      )}
    </ToastCtx.Provider>
  );
}
export const useToast = () => useContext(ToastCtx);

/** A check in a soft circle, as on the site's «У порівнянні» button. */
export function CheckIcon({ color, size = 16 }: { color: string; size?: number }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 20 20">
      <Circle cx={10} cy={10} r={9} fill={color} opacity={0.22} />
      <Path d="M5.8 10.4l2.8 2.8 5.6-6" stroke={color} strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round" fill="none" />
    </Svg>
  );
}
