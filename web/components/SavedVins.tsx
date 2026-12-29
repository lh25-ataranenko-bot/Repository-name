"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useStore } from "@/lib/store";
import { copyText, readVins, vinDate, writeVins, type SavedVin } from "@/lib/vins";

/** The account's list of saved VINs: open the full report, copy the VIN, or remove it. */
export function SavedVins() {
  const { toast } = useStore();
  const [list, setList] = useState<SavedVin[]>([]);
  useEffect(() => setList(readVins()), []);
  const remove = (vin: string) => { const l = list.filter((x) => x.vin !== vin); setList(l); writeVins(l); };
  return (
    <section className="stack"><h2>Збережені VIN</h2>
      {list.length ? (
        <div className="tbl-wrap"><table>
          <thead><tr><th>Авто</th><th>VIN</th><th>Збережено</th><th /></tr></thead>
          <tbody>{list.map((x) => (
            <tr key={x.vin}><td><b>{x.title}</b></td><td className="mono small"><span className="vin-cell">{x.vin}
              <button type="button" className="vin-copy inline" aria-label={`Скопіювати VIN ${x.vin}`} title="Скопіювати VIN" onClick={async () => toast(await copyText(x.vin) ? "VIN скопійовано" : "Не вдалося скопіювати")}>
                <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="8" y="8" width="12" height="12" rx="2" /><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3" /></svg></button></span></td><td className="small muted">{vinDate(x.at) || "—"}</td>
              <td><div className="row" style={{ justifyContent: "flex-end" }}>
                <Link className="btn btn-sm" href={`/vin?v=${x.vin}`}>Звіт</Link>
                <button className="btn-sm btn-ghost" onClick={() => remove(x.vin)}>Прибрати</button>
              </div></td></tr>
          ))}</tbody>
        </table></div>
      ) : <div className="empty"><b>Збережених VIN поки немає</b><span>Перевірте авто за VIN і натисніть «Зберегти» — VIN з’явиться тут.</span><Link className="btn" href="/vin">Перевірити VIN</Link></div>}
      <p className="small muted">Список зберігається лише в цьому браузері.</p>
    </section>
  );
}
