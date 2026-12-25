import { Image, View } from "react-native";
import { API_BASE } from "@/lib/api";
import { BODIES } from "@/lib/carArt";

/** A small car in the colour of its column on the compare screen (the site's swatch): the body type's studio picture,
 *  cropped to the car, with the column colour laid over it the way the site does (blend mode "color" plus a light
 *  "multiply"), so the car keeps its light, shade, glass and wheels and is only recoloured, not flattened to a silhouette. */
export function CarSwatch({ body, color, size = 34 }: { body?: string | null; color: string; size?: number }) {
  const b = body && BODIES.includes(body) ? body : "sedan";
  const w = size * 1.28, h = w * 0.5625, boxH = Math.round(size * 0.5); // the picture is 16:9 with air around the car
  const uri = `${API_BASE}/api/art/bodies/${b}.webp`;
  const pic = { position: "absolute", width: w, height: h, left: (size - w) / 2, top: boxH * 0.54 - h * 0.54 } as const;
  return (
    <View style={{ width: size, height: boxH, overflow: "hidden", isolation: "isolate" }} accessible={false}>
      <Image source={{ uri }} resizeMode="contain" style={pic} />
      {/* the colour, shaped like the car: its hue over the picture's light and shade */}
      <Image source={{ uri }} resizeMode="contain" style={[pic, { tintColor: color, mixBlendMode: "color" }]} />
      <Image source={{ uri }} resizeMode="contain" style={[pic, { tintColor: color, mixBlendMode: "multiply", opacity: 0.35 }]} />
    </View>
  );
}
