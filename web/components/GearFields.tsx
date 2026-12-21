"use client";

import { AUTO_TYPES } from "@/lib/format";
import { optList, type Options } from "@/lib/options";

export interface Gear { trans: string; trans_type: string }

/**
 * Gearbox: manual or automatic first; with "automatic" a second field narrows it down to the kind of
 * automatic (torque-converter, DSG/DCT robot, CVT, electric reducer), since they differ a lot in
 * reliability and running costs. With `opts` (see useOptions) only the kinds the chosen model has are offered.
 */
export function GearFields({ value, onChange, idPrefix, opts }: { value: Gear; onChange: (v: Gear) => void; idPrefix: string; opts?: Options | null }) {
  const gears = optList([["automatic", "Автоматична"], ["manual", "Механіка"]], opts?.trans, value.trans);
  const types = optList(Object.entries(AUTO_TYPES), opts?.trans_types, value.trans_type);
  return (
    <>
      <div className="field"><label htmlFor={`${idPrefix}-trans`}>Коробка</label>
        <select id={`${idPrefix}-trans`} value={value.trans} onChange={(e) => onChange({ trans: e.target.value, trans_type: "" })}>
          <option value="any">Будь-яка</option>{gears.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select></div>
      {value.trans === "automatic" && (
        <div className="field"><label htmlFor={`${idPrefix}-ttype`}>Тип автомата</label>
          <select id={`${idPrefix}-ttype`} value={value.trans_type} onChange={(e) => onChange({ ...value, trans_type: e.target.value })}>
            <option value="">Будь-який автомат</option>
            {types.map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select></div>
      )}
    </>
  );
}
