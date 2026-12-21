"use client";

import { FUEL, HYBRID_TYPES } from "@/lib/format";
import { optList, type Options } from "@/lib/options";

export interface Fuel { fuel: string; hybrid_type: string }

/**
 * Fuel; with "hybrid" a second field asks which kind (mild, full parallel, full series-parallel, plug-in,
 * range-extended), since they drive, consume and cost very differently. With `opts` only what exists is offered.
 */
export function FuelFields({ value, onChange, idPrefix, opts }: { value: Fuel; onChange: (v: Fuel) => void; idPrefix: string; opts?: Options | null }) {
  const fuels = optList(Object.entries(FUEL), opts?.fuels, value.fuel);
  const types = optList(Object.entries(HYBRID_TYPES), opts?.hybrid_types, value.hybrid_type);
  return (
    <>
      <div className="field"><label htmlFor={`${idPrefix}-fuel`}>Паливо</label>
        <select id={`${idPrefix}-fuel`} value={value.fuel} onChange={(e) => onChange({ fuel: e.target.value, hybrid_type: "" })}>
          <option value="any">Будь-яке</option>{fuels.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select></div>
      {value.fuel === "hybrid" && (
        <div className="field"><label htmlFor={`${idPrefix}-htype`}>Тип гібриду</label>
          <select id={`${idPrefix}-htype`} value={value.hybrid_type} onChange={(e) => onChange({ ...value, hybrid_type: e.target.value })}>
            <option value="">Будь-який гібрид</option>
            {types.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select></div>
      )}
    </>
  );
}
