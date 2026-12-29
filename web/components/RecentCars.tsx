"use client";

import { useEffect, useState } from "react";
import { CarCard } from "./CarCard";
import { ResetFilters } from "./ResetFilters";
import { api } from "@/lib/api";
import { clearRecent, readRecent } from "@/lib/recent";
import type { Car } from "@/lib/types";

/** «Нещодавно переглянуті»: the last cars opened in this browser; hidden until there is at least one. */
export function RecentCars({ limit = 4 }: { limit?: number }) {
  const [cars, setCars] = useState<Car[]>([]);
  useEffect(() => {
    const slugs = readRecent().slice(0, limit);
    if (!slugs.length) return;
    Promise.all(slugs.map((s) => api<Car>(`/api/cars/${s}`).catch(() => null))).then((r) => setCars(r.filter(Boolean) as Car[]));
  }, [limit]);
  if (!cars.length) return null;
  return (
    <section className="stack" style={{ marginTop: 44 }}>
      <div className="spread"><h2>Нещодавно переглянуті</h2>
        <ResetFilters label="Очистити" onClick={() => { clearRecent(); setCars([]); }} /></div>
      <div className="cards">{cars.map((c) => <CarCard key={c.slug} car={c} />)}</div>
    </section>
  );
}
