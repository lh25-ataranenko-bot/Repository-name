"use client";

import { AUTO_TYPES } from "@/lib/format";

export interface Gear { trans: string; trans_type: string }

/**
 * Gearbox: manual or automatic first; with "automatic" a second field narrows it down to the kind of
 * automatic (torque-converter, DSG/DCT robot, CVT, electric reducer), since they differ a lot in
 * reliability and running costs.
 */
export function GearFields({ value, onChange, idPrefix }: { value: Gear; onChange: (v: Gear) => void; idPrefix: string }) {
  return (
    <>
      <div className="field"><label htmlFor={`${idPrefix}-trans`}>Коробка</label>
        <select id={`${idPrefix}-trans`} value={value.trans} onChange={(e) => onChange({ trans: e.target.value, trans_type: "" })}>
          <option value="any">Будь-яка</option><option value="automatic">Автоматична</option><option value="manual">Механіка</option>
        </select></div>
      {value.trans === "automatic" && (
        <div className="field"><label htmlFor={`${idPrefix}-ttype`}>Тип автомата</label>
          <select id={`${idPrefix}-ttype`} value={value.trans_type} onChange={(e) => onChange({ ...value, trans_type: e.target.value })}>
            <option value="">Будь-який автомат</option>
            {Object.entries(AUTO_TYPES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select></div>
      )}
    </>
  );
}
