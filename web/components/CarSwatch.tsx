import { BODIES } from "@/lib/carArt";

/**
 * A small car in the colour of its column on the compare page: the same studio picture of the body type as on the
 * car cards, cropped to the car and tinted (the tint keeps the picture's light and shade, so it still reads as a car).
 */
export function CarSwatch({ body, color, title }: { body?: string | null; color: string; title?: string }) {
  const b = body && BODIES.includes(body) ? body : "sedan";
  return <span className="car-swatch" title={title} aria-hidden={title ? undefined : true}
    style={{ "--c": color, "--img": `url(/api/art/bodies/${b}.webp)` } as React.CSSProperties} />;
}
