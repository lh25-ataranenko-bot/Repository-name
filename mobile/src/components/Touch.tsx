import { useStore } from "@/lib/store";
import { router, useGlobalSearchParams, usePathname } from "expo-router";
import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import {
  AccessibilityInfo, Animated, Modal, PanResponder, Platform, Pressable, ScrollView, Text, View, useWindowDimensions,
  type PressableProps, type StyleProp, type ViewStyle,
} from "react-native";
import Svg, { Defs, LinearGradient, Rect, Stop } from "react-native-svg";
import { ff } from "@/lib/fonts";
import { useTheme } from "@/lib/theme";

/* Touches, as on the website: a pressed button swells like a bubble; holding a button (hint terms excepted) opens a
 * small window with what it leads to or does; a horizontal swipe goes back (to the right) or forward (to the left). */

/* ---------- reduced motion: no swelling, no springs ---------- */
let reduceMotion = false;
AccessibilityInfo.isReduceMotionEnabled().then((v) => { reduceMotion = v; }).catch(() => null);
AccessibilityInfo.addEventListener("reduceMotionChanged", (v) => { reduceMotion = v; });

/* ---------- the long-press window ---------- */
export type PeekAction = { label: string; icon?: string; run: () => void };
export type PeekData = { kicker: string; title: string; text?: string; facts?: [string, string][]; art?: ReactNode; actions: PeekAction[] };

const PeekCtx = createContext<(p: PeekData) => void>(() => {});
export const usePeek = () => useContext(PeekCtx);

export function PeekProvider({ children }: { children: ReactNode }) {
  const t = useTheme();
  const { width } = useWindowDimensions();
  const [peek, setPeek] = useState<PeekData | null>(null);
  const scale = useRef(new Animated.Value(1)).current;
  const show = useCallback((p: PeekData) => {
    setPeek(p);
    scale.setValue(reduceMotion ? 1 : 0.92);
    if (!reduceMotion) Animated.spring(scale, { toValue: 1, useNativeDriver: true, speed: 18, bounciness: 9 }).start();
  }, [scale]);
  const close = () => setPeek(null);
  const w = Math.min(340, width - 32);
  const box = { backgroundColor: t.surface, borderColor: t.line, borderWidth: 1, shadowColor: "#000", shadowOpacity: 0.22, shadowRadius: 20, shadowOffset: { width: 0, height: 10 }, elevation: 12 } as const;
  return (
    <PeekCtx.Provider value={show}>
      {children}
      <Modal visible={!!peek} transparent animationType="fade" statusBarTranslucent onRequestClose={close}>
        <Pressable onPress={close} accessibilityLabel="Закрити"
          // the site's backdrop: a light dim with the page blurred behind (the browser blurs; the phone dims a little more)
          style={[{ flex: 1, backgroundColor: Platform.OS === "web" ? "rgba(0,0,0,.18)" : "rgba(0,0,0,.32)", alignItems: "center", justifyContent: "center", padding: 16, gap: 12 },
            Platform.OS === "web" ? ({ backdropFilter: "blur(10px)", WebkitBackdropFilter: "blur(10px)" } as object) : null]}>
          {peek && (
            <>
              <Animated.View style={[box, { width: w, borderRadius: 22, overflow: "hidden", maxHeight: "70%", transform: [{ scale }] }]}>
                <Pressable onPress={() => null} accessible={false}>
                  <ScrollView bounces={false}>
                    {peek.art && <View style={{ backgroundColor: t.surface2, borderBottomColor: t.line, borderBottomWidth: 1, alignItems: "center" }}>{peek.art}</View>}
                    <View style={{ padding: 20, paddingBottom: 18, gap: 4 }} accessibilityRole="summary">
                      {/* the site's peek head: a soft band from the second surface down to the card */}
                      <Svg style={{ position: "absolute", left: 0, top: 0, right: 0, bottom: 0 }} width="100%" height="100%" accessible={false}>
                        <Defs><LinearGradient id="ph" x1="0" y1="0" x2="0" y2="1"><Stop offset="0" stopColor={t.surface2} /><Stop offset="1" stopColor={t.surface} /></LinearGradient></Defs>
                        <Rect width="100%" height="100%" fill="url(#ph)" />
                      </Svg>
                      <Text style={{ fontSize: 12, fontFamily: ff("body", 600), color: t.muted, letterSpacing: 0.5 }}>{peek.kicker}</Text>
                      <Text style={{ fontSize: 21, fontFamily: ff("display", 700), color: t.ink, lineHeight: 26 }}>{peek.title}</Text>
                      {!!peek.text && <Text style={{ fontSize: 15, fontFamily: ff("body"), color: t.muted, lineHeight: 21, marginTop: 2 }}>{peek.text}</Text>}
                      {!!peek.facts?.length && (
                        <View style={{ marginTop: 8, gap: 3 }}>
                          {peek.facts.map(([k, v]) => <Text key={k} style={{ fontSize: 14, fontFamily: ff("body"), color: t.ink, lineHeight: 21 }}>•  {k}: <Text style={{ fontFamily: ff("body", 700) }}>{v}</Text></Text>)}
                        </View>
                      )}
                    </View>
                  </ScrollView>
                </Pressable>
              </Animated.View>
              <Animated.View style={[box, { width: Math.min(270, w * 0.8), borderRadius: 16, overflow: "hidden", transform: [{ scale }] }]}>
                {peek.actions.map((a, i) => (
                  <Pressable key={a.label} accessibilityRole="button" onPress={() => { close(); a.run(); }}
                    style={({ pressed }) => ({ flexDirection: "row", justifyContent: "space-between", alignItems: "center", gap: 12, paddingVertical: 13, paddingHorizontal: 16,
                      borderTopWidth: i ? 1 : 0, borderTopColor: t.line, backgroundColor: pressed ? t.surface2 : t.surface })}>
                    <Text style={{ fontSize: 16, fontFamily: ff("body"), color: t.ink }}>{a.label}</Text>
                    <Text style={{ fontSize: 16, color: t.ink }} accessible={false}>{a.icon ?? ""}</Text>
                  </Pressable>
                ))}
              </Animated.View>
            </>
          )}
        </Pressable>
      </Modal>
    </PeekCtx.Provider>
  );
}

/** A window for a button that opens another screen: what is there and "Open". */
export const linkPeek = (peek: (p: PeekData) => void, title: string, text: string | undefined, go: () => void) => () =>
  peek({ kicker: "Розділ AutoWise", title, text, actions: [{ label: "Відкрити", icon: "→", run: go }] });

/* ---------- the press bubble ---------- */
const APressable = Animated.createAnimatedComponent(Pressable);

/** A Pressable that swells while pressed (a little for big cards, more for buttons), like the site's glass buttons. */
export function Bubble({ style, swell = 1.1, onPressIn, onPressOut, children, ...p }: Omit<PressableProps, "style" | "children"> & { style?: StyleProp<ViewStyle>; swell?: number; children?: ReactNode }) {
  const s = useRef(new Animated.Value(1)).current;
  const to = (v: number) => { if (reduceMotion) return; Animated.spring(s, { toValue: v, useNativeDriver: true, speed: 40, bounciness: 7 }).start(); };
  return (
    <APressable {...p} delayLongPress={p.delayLongPress ?? 450}
      onPressIn={(e) => { to(swell); onPressIn?.(e); }} onPressOut={(e) => { to(1); onPressOut?.(e); }}
      style={[style, { transform: [{ scale: s }] }]}>
      {children}
    </APressable>
  );
}

/* ---------- swipes: right goes back, left goes forward ---------- */
type Entry = { pathname: string; params: Record<string, string> };

export function SwipeNav({ children }: { children: ReactNode }) {
  const t = useTheme();
  const pathname = usePathname();
  const params = useGlobalSearchParams();
  const here = useRef<Entry>({ pathname, params: {} });
  const forward = useRef<Entry[]>([]);
  const ours = useRef(false);
  const [side, setSide] = useState<"left" | "right">("left");
  const [ready, setReady] = useState(false);
  const op = useRef(new Animated.Value(0)).current;
  const dx = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    const flat: Record<string, string> = {};
    const segs = new Set(pathname.split("/").map(decodeURIComponent));
    for (const [k, v] of Object.entries(params)) { const s = Array.isArray(v) ? v[0] : v; if (s != null && !segs.has(s)) flat[k] = s; }
    here.current = { pathname, params: flat };
    // somewhere new by a tap: there is nothing ahead any more
    if (ours.current) ours.current = false; else forward.current = [];
  }, [pathname, params]);

  const can = (d: number) => (d < 0 ? router.canGoBack() : forward.current.length > 0);
  const step = (d: number) => {
    if (!can(d)) return;
    ours.current = true;
    if (d < 0) { forward.current.push(here.current); router.back(); }
    else { const n = forward.current.pop()!; router.push({ pathname: n.pathname as never, params: n.params }); }
  };
  const hide = () => { op.setValue(0); setReady(false); };
  const pan = useRef(PanResponder.create({
    onMoveShouldSetPanResponder: (_, g) =>
      Math.abs(g.dx) > 18 && Math.abs(g.dx) > Math.abs(g.dy) * 1.6
      // the phone's own edge swipe already goes back on iPhone: leave the edge to it
      && !(Platform.OS === "ios" && g.x0 < 30),
    onPanResponderMove: (_, g) => {
      const d = g.dx > 0 ? -1 : 1, p = Math.min(1, Math.abs(g.dx) / 90), ok = can(d);
      setSide(g.dx > 0 ? "left" : "right");
      setReady(p >= 1 && ok);
      op.setValue(ok ? p : p * 0.35);
      dx.setValue((g.dx > 0 ? -1 : 1) * (1 - p) * 40);
    },
    onPanResponderRelease: (_, g) => {
      hide();
      if (Math.abs(g.dx) >= 90 || (Math.abs(g.dx) > 50 && Math.abs(g.vx) > 0.6)) step(g.dx > 0 ? -1 : 1);
    },
    onPanResponderTerminate: hide,
    onPanResponderTerminationRequest: () => true,
  })).current;

  return (
    <View style={{ flex: 1 }} {...pan.panHandlers}>
      {children}
      <Animated.View pointerEvents="none" accessibilityElementsHidden importantForAccessibility="no-hide-descendants"
        style={{ position: "absolute", top: "45%", [side]: 8, width: 46, height: 46, borderRadius: 23, alignItems: "center", justifyContent: "center",
          backgroundColor: t.surface, borderColor: t.line, borderWidth: 1, shadowColor: "#000", shadowOpacity: 0.18, shadowRadius: 10, shadowOffset: { width: 0, height: 4 }, elevation: 6,
          opacity: op, transform: [{ translateX: dx }] }}>
        <Text style={{ fontSize: 26, lineHeight: 28, color: ready ? t.needle : t.ink }}>{side === "left" ? "‹" : "›"}</Text>
      </Animated.View>
    </View>
  );
}

/* ---------- back to the top ---------- */
/** Shows the "↑" button once the list is two screens down; pass `onScroll` to the list and `scrollTop` to the button. */
export function useToTop() {
  const { height } = useWindowDimensions();
  const [show, setShow] = useState(false);
  const onScroll = (e: { nativeEvent: { contentOffset: { y: number } } }) => {
    const v = e.nativeEvent.contentOffset.y > height * 2;
    if (v !== show) setShow(v);
  };
  return { show, onScroll };
}

export function ToTop({ show, onPress }: { show: boolean; onPress: () => void }) {
  const t = useTheme();
  const { compare } = useStore();
  const path = usePathname();
  // above the floating "Compare (N)" capsule of the sections
  const lift = compare.length > 0 && ["/", "/catalog", "/tco", "/account"].includes(path) ? 62 : 0;
  if (!show) return null;
  return (
    <Bubble onPress={onPress} accessibilityRole="button" accessibilityLabel="Догори" swell={1.2}
      style={{ position: "absolute", right: 16, bottom: 24 + lift, width: 48, height: 48, borderRadius: 24, alignItems: "center", justifyContent: "center",
        backgroundColor: t.surface, borderColor: t.line, borderWidth: 1, shadowColor: "#000", shadowOpacity: 0.2, shadowRadius: 12, shadowOffset: { width: 0, height: 5 }, elevation: 8 }}>
      <Text style={{ fontSize: 22, color: t.ink, fontWeight: "600" }}>↑</Text>
    </Bubble>
  );
}
