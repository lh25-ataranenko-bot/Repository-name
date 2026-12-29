"use client";

import { CarSwatch } from "@/components/CarSwatch";
import { Eyebrow } from "@/components/Eyebrow";
import Link from "next/link";
import { Hint } from "@/components/Hint";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef, useState, type RefObject } from "react";
import { CarPicker } from "@/components/CarPicker";
import { BestForMe } from "@/components/BestForMe";
import { PrintButton } from "@/components/PrintButton";
import { ScoreBars } from "@/components/ScoreBars";
import { VinLookup } from "@/components/VinLookup";
import { api } from "@/lib/api";
import { COLORS, fxCell, fxLabel, nameOf, shortOf, usd } from "@/lib/format";
import { useStore } from "@/lib/store";
import type { Car, CompareResult } from "@/lib/types";

function Compare() {
  const { compare, setCompare, toggleCompare, years, setYear, user, toast, ready, showPrices, currency } = useStore();
  const [data, setData] = useState<CompareResult | null>(null);
  const [group, setGroup] = useState("all");
  const [hideSame, setHideSame] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0); // "Спробувати ще" asks again
  const wrap = useRef<HTMLDivElement>(null);

  const params = useSearchParams();
  useEffect(() => {
    const add = params.get("add")?.split(",").filter(Boolean) ?? [];
    if (ready && add.length) setCompare(params.get("years") !== null ? add.slice(0, 5) : [...new Set([...add, ...compare])].slice(0, 5));
    // a shared link also carries the chosen production years: years=slug:2018,slug2:2016
    for (const part of params.get("years")?.split(",") ?? []) {
      const [s, y] = part.split(":");
      if (ready && s && Number(y)) setYear(s, Number(y));
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready]);
  useEffect(() => {
    if (!ready || compare.length < 2) return setData(null);
    const chosen = Object.fromEntries(compare.filter((s) => years[s]).map((s) => [s, years[s]]));
    let stale = false; // an older, slower answer must not overwrite a newer one
    api<CompareResult>("/api/compare", { method: "POST", json: { slugs: compare, years: chosen } })
      .then((d) => { if (!stale) { setData(d); setError(null); } })
      .catch((e) => { if (!stale) setError(e.message); });
    return () => { stale = true; };
  }, [compare, ready, years, attempt]);

  const move = (i: number, d: number) => {
    const L = [...compare];
    [L[i], L[i + d]] = [L[i + d], L[i]];
    setCompare(L);
  };
  const [shared, setShared] = useState<string | null>(null);
  const share = async () => {
    const y = compare.filter((s) => years[s]).map((s) => `${s}:${years[s]}`).join(",");
    const url = `${location.origin}/compare?add=${compare.join(",")}&years=${y}`;
    // phones: the system share sheet (messengers, mail); elsewhere the link goes to the clipboard
    if (typeof navigator.share === "function" && window.matchMedia("(pointer: coarse)").matches) {
      try { await navigator.share({ title: "Порівняння авто — AutoWise", url }); return; } catch { /* closed: fall back to copying */ }
    }
    try {
      await navigator.clipboard.writeText(url);
      toast("Посилання на порівняння скопійовано");
      setShared(null);
    } catch {
      setShared(url); // clipboard blocked: show the link to copy by hand
    }
  };
  const save = async () => {
    if (!user) return toast("Увійдіть у кабінет, щоб зберігати порівняння");
    await api("/api/me/comparisons", { method: "POST", json: { name: data!.cars.map((c) => c.model).join(" vs "), slugs: compare } });
    toast("Порівняння збережено в кабінеті");
  };

  const picker = (
    <div className="row"><label htmlFor="addCar">Додати авто</label>
      <CarPicker id="addCar" exclude={compare} placeholder="Пошук: марка, модель, двигун" onChange={(s) => toggleCompare(s)} /></div>
  );
  // adding by VIN: folded into one line once there is a table to look at
  const byVin = (open: boolean) => (
    <details className="panel vin-panel" open={open}>
      <summary><span className="vin-sum-t">Додати авто за VIN</span><span className="small muted">визначимо модель і рік, підберемо модифікацію</span></summary>
      <p className="small muted" style={{ marginTop: 10 }}>Введіть VIN — ми визначимо марку, модель і рік та підберемо модифікацію з каталогу. Потім введіть VIN другого авто.</p>
      <VinLookup id="cmpVin" autoPick exclude={compare} actionLabel="+ До порівняння"
        onPick={(c) => toggleCompare(c.slug)} />
    </details>
  );
  const head = (
    <div className="page-head art art-compare"><Eyebrow label="Порівняння" stats={[[`${compare.length} з 5`, "обрано"]]} /><h1>Порівняння модифікацій</h1>
      <p>Найкраще значення в рядку виділене. Якщо характеристики немає, показано «Немає даних»: значення іншої версії ми не підставляємо.</p></div>
  );
  if (ready && compare.length < 2) {
    return <>{head}{byVin(true)}<div className="empty"><b>Для порівняння потрібно щонайменше 2 автомобілі</b><span>Зараз обрано: {compare.length}. Додайте модифікації з каталогу або зі списку нижче.</span>{picker}<Link className="btn" href="/catalog">Відкрити каталог</Link></div></>;
  }
  if (error) return <>{head}
    <div className="notice stack" role="alert" style={{ gap: 8 }}>
      <b>Не вдалося завантажити порівняння</b>
      <span>Сервер не відповів або тимчасово недоступний. Обрані авто збережено — спробуйте ще раз за мить.</span>
      <div><button onClick={() => { setError(null); setAttempt((n) => n + 1); }}>Спробувати ще</button></div>
    </div></>;
  if (!data) return <>{head}<p className="loading">Завантаження порівняння…</p></>;
  const cars = data.cars;
  const canAdd = cars.length < 5;

  return (
    <>
      {head}
      <section className="panel stack cmp-summary" aria-labelledby="sumTitle">
        <h3 id="sumTitle">Підсумок</h3>
        {(() => {
          const w = cars.find((c) => c.slug === data.winner)!;
          const ws = data.summary.find((s) => s.slug === data.winner)!;
          return <div className="notice info">За рівних ваг категорій найвищий загальний бал у <b>{nameOf(w)}</b>: {ws.score}/100. Змінити пріоритети можна в розділі <Link href="/rating">Рейтинг</Link>.</div>;
        })()}
        <BestForMe cars={cars} colors={COLORS} />
        <div className="cmp-sum-grid">
          {data.summary.map((s, i) => (
            <div className="stack" style={{ gap: 4 }} key={s.slug}>
              <div className="row" style={{ gap: 8, flexWrap: "nowrap" }}><CarSwatch body={cars[i].body} color={COLORS[i]} /><b style={{ minWidth: 0 }}>{nameOf(cars[i])}</b><span className="pill plain" style={{ flex: "none" }}>{s.score ?? "—"}/100</span></div>
              <ul className="reasons" style={{ margin: 0 }}>
                {s.leads.length > 0 && <li>Найкраще серед обраних: {s.leads.join(", ")}</li>}
                {s.weak.length > 0 && <li className="minus">Найслабше: {s.weak.join(", ")}</li>}
                {showPrices
                  ? <li className="note">5 років володіння: {s.tco_5y != null ? usd(s.tco_5y) : "немає даних"}</li>
                  : <li className="note">Утримання на рік: {cars[i].running_per_year != null ? usd(cars[i].running_per_year) : "немає даних"}</li>}
              </ul>
            </div>
          ))}
        </div>
      </section>
      {byVin(false)}
      <div className="stack">
        <div className="spread">
          <div className="chips" role="group" aria-label="Категорії">
            {["all", ...data.table.map((g) => g.group)].map((g) => (
              <button key={g} className="chip" aria-pressed={group === g} onClick={() => setGroup(g)}>{g === "all" ? "Усе" : g}</button>
            ))}
          </div>
          <label className="check"><input type="checkbox" checked={hideSame} onChange={(e) => setHideSame(e.target.checked)} /> Приховати однакові</label>
        </div>
        <StickyHeads wrap={wrap} cars={cars} addCol={canAdd} />
        <div className="tbl-wrap cmp-wrap" ref={wrap}>
          <table className="cmp">
            <thead><tr><th>Характеристика</th>{cars.map((c, i) => (
              <th key={c.slug}><div className="colhead">
                <span className="row" style={{ gap: 6 }}><CarSwatch body={c.body} color={COLORS[i]} /><span className="nm">{c.brand} {shortOf(c)}</span></span>
                {showPrices && c.year_from && c.year_to && (
                  <select aria-label={`Рік випуску ${c.brand} ${shortOf(c)}`} value={c.for_year ?? ""} style={{ width: "auto", padding: "3px 6px", fontSize: 13 }}
                    onChange={(e) => setYear(c.slug, e.target.value ? Number(e.target.value) : null)}>
                    <option value="">Рік ціни: {c.year_ref}</option>
                    {Array.from({ length: c.year_to - c.year_from + 1 }, (_, k) => c.year_from! + k).map((y) => <option key={y} value={y}>Авто {y} року</option>)}
                  </select>
                )}
                <span className="tools">
                  <button className="icon-btn btn-sm" disabled={i === 0} onClick={() => move(i, -1)} aria-label="Посунути ліворуч">←</button>
                  <button className="icon-btn btn-sm" disabled={i === cars.length - 1} onClick={() => move(i, 1)} aria-label="Посунути праворуч">→</button>
                  <Link className="icon-btn btn-sm btn" href={`/cars/${c.slug}`}>Деталі</Link>
                  <button className="icon-btn btn-sm" onClick={() => toggleCompare(c.slug)} aria-label="Прибрати">×</button>
                </span></div></th>
            ))}
            {canAdd && <th className="addcol"><div className="colhead"><label className="small muted" htmlFor="addCar">+ Додати авто ({cars.length} з 5)</label>
              <CarPicker id="addCar" exclude={compare} placeholder="Марка, модель, двигун" onChange={(s) => toggleCompare(s)} /></div></th>}
            </tr></thead>
            <tbody>
              {data.table.filter((g) => group === "all" || g.group === group).map((g) => {
                const rows = g.rows.filter((r) => !(hideSame && r.same));
                if (!rows.length) return null;
                return [
                  <tr className="grp" key={g.group}><th colSpan={cars.length + 1 + (canAdd ? 1 : 0)}><span className="grp-t">{g.group}</span></th></tr>,
                  ...rows.map((r) => (
                    <tr key={g.group + r.label}><th scope="row">{fxLabel(r.label, currency)}</th>
                      {r.values.map((v, i) => <td key={i} className={r.best.includes(i) ? "best" : ""}>{v == null ? <span className="nd">Немає даних</span> : r.hints?.[i] ? <Hint info={r.hints[i]}>{v}</Hint> : fxCell(r.label, v, currency)}
                        {r.lead && r.best.includes(i) && r.best.length < cars.length && <span className="lead" title="На стільки краще за наступне значення серед обраних">{fxCell(r.label, r.lead, currency)}</span>}</td>)}
                      {canAdd && <td className="addcol" />}</tr>
                  )),
                ];
              })}
            </tbody>
          </table>
        </div>
        <div className="row" style={{ justifyContent: "flex-end" }}><div className="row"><button onClick={share} className="share-btn"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="18" cy="5" r="2.6" /><circle cx="6" cy="12" r="2.6" /><circle cx="18" cy="19" r="2.6" /><path d="M8.3 10.8l7.4-4.4M8.3 13.2l7.4 4.4" /></svg>Поділитися</button><PrintButton /><button onClick={save}>Зберегти порівняння</button><Link className="btn" href="/tco">Порахувати витрати →</Link></div></div>
        {shared && <div className="field"><label htmlFor="share-url">Скопіюйте посилання</label><input id="share-url" readOnly value={shared} onFocus={(e) => e.target.select()} /></div>}
      </div>
      <section style={{ marginTop: 36 }}>
        <div className="panel stack">
          <h3>Оцінки за категоріями</h3>
          <div className="legend">{cars.map((c, i) => <span key={c.slug}><CarSwatch body={c.body} color={COLORS[i]} />{shortOf(c)}</span>)}</div>
          <ScoreBars series={cars.map((c, i) => ({ color: COLORS[i], scores: c.scores }))} showPrices={showPrices} />
        </div>
      </section>
    </>
  );
}

/** The cars' names stay in view while the long table scrolls: a bar under the site header that mirrors the
 *  table's columns (their widths and the sideways scroll), shown once the table's own head has scrolled away. */
function StickyHeads({ wrap, cars, addCol }: { wrap: RefObject<HTMLDivElement | null>; cars: Car[]; addCol: boolean }) {
  const bar = useRef<HTMLDivElement>(null);
  const inner = useRef<HTMLDivElement>(null);
  const [cols, setCols] = useState<number[]>([]);
  useEffect(() => {
    const w = wrap.current, table = w?.querySelector("table"), head = table?.querySelector("thead");
    if (!w || !table || !head) return;
    let raf = 0;
    const measure = () => setCols([...head.querySelectorAll("tr > th")].map((th) => th.getBoundingClientRect().width));
    const place = () => {
      raf = 0;
      const b = bar.current; if (!b) return;
      const top = Math.max(0, document.querySelector(".top")?.getBoundingClientRect().bottom ?? 0);
      const hr = head.getBoundingClientRect(), tr = table.getBoundingClientRect(), wr = w.getBoundingClientRect();
      b.classList.toggle("on", hr.bottom < top + 4 && tr.bottom > top + b.offsetHeight + 60);
      b.style.left = `${wr.left}px`; b.style.width = `${wr.width}px`;
      if (inner.current) inner.current.style.transform = `translateX(${-w.scrollLeft}px)`;
    };
    const req = () => { if (!raf) raf = requestAnimationFrame(place); };
    const ro = new ResizeObserver(() => { measure(); req(); });
    ro.observe(table);
    addEventListener("scroll", req, { passive: true }); addEventListener("resize", req); w.addEventListener("scroll", req, { passive: true });
    measure(); place();
    return () => { ro.disconnect(); removeEventListener("scroll", req); removeEventListener("resize", req); w.removeEventListener("scroll", req); cancelAnimationFrame(raf); };
  }, [wrap, cars.length, addCol]);
  return (
    <div className="cmp-bar" ref={bar} aria-hidden="true">
      <div className="cmp-bar-in" ref={inner} style={{ paddingLeft: cols[0] ?? 0 }}>
        {cols.slice(1).map((width, i) => (
          <div key={i} className="cmp-bar-cell" style={{ width }}>
            {cars[i] && <><CarSwatch body={cars[i].body} color={COLORS[i]} /><span><span className="br">{cars[i].brand} </span>{shortOf(cars[i])}</span></>}
          </div>
        ))}
      </div>
      <div className="cmp-bar-first" style={{ width: cols[0] ?? 0 }}>Порівняння</div>
    </div>
  );
}

export default function ComparePage() {
  return <Suspense fallback={<p className="loading">Завантаження…</p>}><Compare /></Suspense>;
}
