import { usePathname } from "expo-router";
import { createContext, useContext, useEffect, useRef, useState, type ComponentRef, type ReactNode } from "react";
import { AccessibilityInfo, Animated, Easing, Platform, Pressable, ScrollView, Text, View, useWindowDimensions, type TextStyle } from "react-native";
import Svg, { Defs, LinearGradient, Rect as SvgRect, Stop } from "react-native-svg";
import { T } from "@/components/ui";
import { ff } from "@/lib/fonts";
import { POP_SHADOW } from "@/lib/glass";
import { useTheme } from "@/lib/theme";
import { api } from "@/lib/api";
import type { Explain, HintInfo } from "@/lib/types";

/* Plain-language hints, as on the site (web/components/Hint.tsx): tapping a term opens a small window next to it, under
 * it if it fits, else above, else as low as fits. The page still scrolls: the window moves with its term, stays on
 * screen, and closes once the term is more than a third of a screen away. Scrolling inside the window scrolls its text.
 * ×, a tap outside or tapping the term again close it. One window at a time. */

type Box = { x: number; y: number; w: number; h: number };
type Open = { id: number; info: HintInfo | null | undefined; measure: (cb: (r: Box | null) => void) => void };
const Ctx = createContext<{ show: (o: Open) => void; hide: () => void; openId: number | null }>({ show: () => {}, hide: () => {}, openId: null });
let seq = 0;
let reduceMotion = false;
AccessibilityInfo.isReduceMotionEnabled().then((v) => { reduceMotion = v; }).catch(() => null);

export function HintHost({ children }: { children: ReactNode }) {
  const t = useTheme();
  const { width: vw, height: vh } = useWindowDimensions();
  const path = usePathname();
  const [cur, setCur] = useState<Open | null>(null);
  const [term, setTerm] = useState<Box | null>(null);
  const [popH, setPopH] = useState(0);
  const offset = useRef<number | null>(null); // the window's top relative to its term, fixed when it opens
  const placedH = useRef(0); // the window height the placement was made for
  const pop = useRef<Box | null>(null);
  const termRef = useRef<Box | null>(null);
  const anim = useRef(new Animated.Value(0)).current;
  const id = cur?.id ?? null;

  const show = (o: Open) => setCur((c) => {
    if (c?.id !== o.id) { offset.current = null; setTerm(null); setPopH(0); anim.setValue(0); }
    return o;
  });
  const hide = () => setCur(null);

  // another screen: the window belongs to the one it was opened on
  useEffect(() => { setCur(null); }, [path]);

  // follow the term while the page scrolls
  useEffect(() => {
    if (!cur) return;
    let alive = true, raf = 0;
    const tick = () => {
      cur.measure((r) => {
        if (!alive) return;
        if (!r || (!r.w && !r.h)) { setCur(null); return; } // the term is gone or hidden
        if (r.y + r.h < -vh * 0.3 || r.y > vh * 1.3) { setCur(null); return; } // scrolled well past its term
        termRef.current = r;
        setTerm((p) => (p && p.x === r.x && p.y === r.y && p.w === r.w && p.h === r.h ? p : r));
      });
      raf = requestAnimationFrame(tick);
    };
    tick();
    return () => { alive = false; cancelAnimationFrame(raf); };
  }, [id, vh]); // eslint-disable-line react-hooks/exhaustive-deps

  // a tap outside the window and its term closes it; a scroll does not
  const down = useRef<{ x: number; y: number } | null>(null);
  const inside = (b: Box | null, x: number, y: number) => !!b && x >= b.x && x <= b.x + b.w && y >= b.y && y <= b.y + b.h;
  const onDown = (x: number, y: number) => { down.current = { x, y }; };
  const onUp = (x: number, y: number) => {
    const d = down.current; down.current = null;
    if (!d || Math.hypot(x - d.x, y - d.y) > 10) return;
    if (!inside(pop.current, x, y) && !inside(termRef.current, x, y)) setCur(null);
  };
  useEffect(() => {
    if (Platform.OS !== "web" || id == null) return;
    const pd = (e: PointerEvent) => onDown(e.clientX, e.clientY), pu = (e: PointerEvent) => onUp(e.clientX, e.clientY);
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") setCur(null); };
    document.addEventListener("pointerdown", pd, true); document.addEventListener("pointerup", pu, true); document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("pointerdown", pd, true); document.removeEventListener("pointerup", pu, true); document.removeEventListener("keydown", esc); };
  }, [id]); // eslint-disable-line react-hooks/exhaustive-deps

  // placement, as the site: a little wider on a phone, at most 55 % of the screen high
  const w = Math.min(340, vw - 24), maxH = Math.round(Math.min(vh * 0.55, vh - 24));
  let box: Box | null = null;
  if (cur && term) {
    const h = Math.min(popH || 200, maxH);
    if (popH && (offset.current == null || placedH.current !== popH)) {
      const first = offset.current == null;
      placedH.current = popH;
      const top = term.y + term.h + 8 + h <= vh - 12 ? term.y + term.h + 8 : term.y - 8 - h >= 12 ? term.y - 8 - h : Math.max(12, vh - h - 12);
      offset.current = top - term.y;
      // placed again when its height changes (text loaded, fonts in); it fades in only the first time
      if (first && reduceMotion) anim.setValue(1); else if (first) Animated.timing(anim, { toValue: 1, duration: 160, easing: Easing.bezier(0.2, 0.8, 0.3, 1), useNativeDriver: true }).start();
    }
    const top = offset.current == null ? term.y + term.h + 8 : Math.max(12, Math.min(term.y + offset.current, vh - h - 12));
    box = { x: Math.max(12, Math.min(term.x, vw - w - 12)), y: top, w, h };
  }
  pop.current = box && popH ? box : null;

  const info = cur?.info;
  return (
    <View style={{ flex: 1 }}
      onTouchStart={Platform.OS === "web" ? undefined : (e) => onDown(e.nativeEvent.pageX, e.nativeEvent.pageY)}
      onTouchEnd={Platform.OS === "web" ? undefined : (e) => onUp(e.nativeEvent.pageX, e.nativeEvent.pageY)}>
      <Ctx.Provider value={{ show, hide, openId: id }}>{children}</Ctx.Provider>
      {cur && box && (
        <Animated.View accessibilityRole="summary" accessibilityLabel={info?.title ?? "Пояснення"}
          onLayout={(e) => { const hh = Math.round(e.nativeEvent.layout.height); if (hh !== popH) setPopH(hh); }}
          style={{ position: "absolute", left: box.x, top: box.y, width: w, maxHeight: maxH, opacity: popH ? anim : 0,
            transform: [{ translateY: anim.interpolate({ inputRange: [0, 1], outputRange: [-4, 0] }) }, { scale: anim.interpolate({ inputRange: [0, 1], outputRange: [0.98, 1] }) }],
            backgroundColor: t.surface, borderRadius: 12, borderWidth: 1, borderColor: t.line, overflow: "hidden", boxShadow: POP_SHADOW }}>
          <ScrollView bounces={false} contentContainerStyle={{ paddingBottom: 11 }} nestedScrollEnabled>
            {info ? (
              <>
                <View style={{ paddingTop: 10, paddingBottom: 9, paddingLeft: 12, paddingRight: 40, borderBottomWidth: 1, borderBottomColor: t.line, flexDirection: "row", alignItems: "center", gap: 7 }}>
                  <Svg style={{ position: "absolute", left: 0, top: 0, right: 0, bottom: 0 }} width="100%" height="100%" accessible={false}>
                    <Defs><LinearGradient id="hb" x1="0" y1="0" x2="0" y2="1"><Stop offset="0" stopColor={t.accent} stopOpacity={0.1} /><Stop offset="1" stopColor={t.accent} stopOpacity={0} /></LinearGradient></Defs>
                    <SvgRect width="100%" height="100%" fill="url(#hb)" />
                  </Svg>
                  <View style={{ width: 7, height: 7, borderRadius: 2, backgroundColor: t.accent }} />
                  <Text style={{ flex: 1, fontSize: 14, lineHeight: 18, color: t.ink, fontFamily: ff("display", 700) }}>{info.title}</Text>
                </View>
                <Text style={{ marginTop: 8, marginHorizontal: 12, fontSize: 13, lineHeight: 19, color: t.ink, fontFamily: ff("body") }}>{info.text}</Text>
                {info.facts.length > 0 && (
                  <View style={{ marginTop: 8, marginHorizontal: 12, paddingTop: 8, gap: 6, borderTopWidth: 1, borderTopColor: t.line, borderStyle: "dashed" }}>
                    {info.facts.map((f) => (
                      <View key={f} style={{ flexDirection: "row", gap: 9 }}>
                        <View style={{ width: 5, height: 5, borderRadius: 3, backgroundColor: t.accent, opacity: 0.65, marginTop: 7 }} />
                        <Text style={{ flex: 1, fontSize: 13, lineHeight: 19, color: t.muted, fontFamily: ff("body") }}>{f}</Text>
                      </View>
                    ))}
                  </View>
                )}
              </>
            ) : (
              <Text style={{ margin: 12, marginRight: 40, fontSize: 13, color: t.muted, fontFamily: ff("body") }}>{info === null ? "Пояснення поки немає." : "Завантаження…"}</Text>
            )}
          </ScrollView>
          <Pressable onPress={hide} hitSlop={10} accessibilityRole="button" accessibilityLabel="Закрити"
            style={{ position: "absolute", top: 5, right: 5, width: 28, height: 28, alignItems: "center", justifyContent: "center", borderRadius: 8 }}>
            <Text style={{ fontSize: 20, lineHeight: 22, color: t.muted }}>×</Text>
          </Pressable>
        </Animated.View>
      )}
    </View>
  );
}

/** A term (gearbox, engine, body, generation code) the reader taps to get a short plain-language explanation.
 *  Either `info` is given, or `slug` + `kind` load it when first opened (the catalogue cards). Without either it is plain text. */
export function Hint({ info: given, slug, kind, text, style, v = "small" }: {
  info?: HintInfo | null; slug?: string; kind?: Exclude<keyof Explain, "assists">; text: string; style?: TextStyle; v?: "h2" | "h3" | "small" | "body" | "eyebrow" | "muted";
}) {
  const t = useTheme();
  const host = useContext(Ctx);
  const id = useRef(++seq).current;
  const term = useRef<ComponentRef<typeof Text>>(null);
  const [loaded, setLoaded] = useState<HintInfo | null | undefined>(undefined);
  const open = host.openId === id;
  const info = given ?? loaded;
  useEffect(() => {
    if (!open || given || loaded !== undefined || !slug || !kind) return;
    api<Explain>(`/api/cars/${encodeURIComponent(slug)}/explain`).then((e) => setLoaded(e[kind] ?? null)).catch(() => setLoaded(null));
  }, [open, given, loaded, slug, kind]);
  const measure = (cb: (r: Box | null) => void) => {
    const el = term.current as unknown as { measureInWindow?: (f: (x: number, y: number, w: number, h: number) => void) => void } | null;
    if (!el?.measureInWindow) { cb(null); return; }
    el.measureInWindow((x, y, w, h) => cb({ x, y, w, h }));
  };
  // the loaded text reaches the open window
  useEffect(() => { if (open) host.show({ id, info, measure }); }, [open, info]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!given && !(slug && kind)) return <T v={v} style={style}>{text}</T>;
  return (
    <T v={v} ref={term} onPress={() => (open ? host.hide() : host.show({ id, info, measure }))} accessibilityRole="button"
      accessibilityState={{ expanded: open }} accessibilityHint="Показує пояснення" suppressHighlighting
      // the site's hint term: tinted with the accent; while its window is open, a soft highlight
      style={[{ color: t.accent, borderRadius: 5 }, open && { backgroundColor: t.accentSoft }, style]}>
      {text}
    </T>
  );
}
