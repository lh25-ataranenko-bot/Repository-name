import { Image, View } from "react-native";
import { API_BASE } from "@/lib/api";
import { BODIES } from "@/lib/carArt";

/** A small car in the colour of its column on the compare screen (the site's swatch): the body type's studio picture,
 *  cropped to the car and tinted, instead of a plain colour square. */
export function CarSwatch({ body, color, size = 34 }: { body?: string | null; color: string; size?: number }) {
  const b = body && BODIES.includes(body) ? body : "sedan";
  const w = size * 1.28, h = w * 0.5625, boxH = Math.round(size * 0.5); // the picture is 16:9 with air around the car
  return (
    <View style={{ width: size, height: boxH, overflow: "hidden" }} accessible={false}>
      <Image source={{ uri: `${API_BASE}/api/art/bodies/${b}.webp` }} resizeMode="contain"
        style={{ position: "absolute", width: w, height: h, left: (size - w) / 2, top: boxH * 0.54 - h * 0.54, tintColor: color }} />
    </View>
  );
}
