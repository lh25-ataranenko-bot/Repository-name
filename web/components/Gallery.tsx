import { api } from "@/lib/api";
import type { CarPhoto } from "@/lib/types";
import type { CarPicture } from "@/lib/carArt";
import { CarArt } from "./CarArt";

/** Photos with author and licence under each one; the AutoWise picture of the body type when there are none. */
export async function Gallery({ slug, body, brand, model, logo, logoDark, alt, car }: { slug: string; body: string; brand: string; model: string; logo?: string | null; logoDark?: string | null; alt: string; car?: CarPicture | null }) {
  const photos = await api<CarPhoto[]>(`/api/cars/${slug}/photos`).catch(() => [] as CarPhoto[]);
  if (!photos.length) return <CarArt body={body} brand={brand} model={model} logo={logo} logoDark={logoDark} alt={alt} car={car} />;
  const [main, ...rest] = photos;
  const credit = (p: CarPhoto) => (
    <figcaption className="small muted">
      Фото: {p.source_url ? <a href={p.source_url} target="_blank" rel="noopener noreferrer">{p.author}</a> : p.author} · {p.license_label}
    </figcaption>
  );
  return (
    <div className="stack" style={{ gap: 8 }}>
      <figure className="photo-main"><img src={main.url} alt={alt} width={main.width} height={main.height} />{credit(main)}</figure>
      {rest.length > 0 && (
        <div className="photo-strip">
          {rest.map((p) => <figure key={p.id}><img src={p.url} alt={alt} width={p.width} height={p.height} loading="lazy" />{credit(p)}</figure>)}
        </div>
      )}
    </div>
  );
}
