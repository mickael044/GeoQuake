import { useEffect, useRef, useState } from "react";
import { MODELS, arrival, distanceFromLag, epicentral, speed, nearestWave, localMagnitude, energyJoules, tntTons } from "./seismo.js";

const num = (v) => (v === "" || v == null ? NaN : Number(String(v).replace(",", ".")));
const locale = (lang) => (lang === "en" ? "en-GB" : "az-AZ");
const fmt = (x, lang, d = 1) =>
  x == null || !Number.isFinite(x) ? "—" : x.toLocaleString(locale(lang), { maximumFractionDigits: d });
function Sci({ x }) {
  if (x == null || !Number.isFinite(x) || x <= 0) return "—";
  const e = Math.floor(Math.log10(x));
  return (
    <>
      {(x / 10 ** e).toFixed(2)} × 10<sup>{e}</sup> J
    </>
  );
}
function fmtTnt(tons, lang) {
  if (tons == null || !Number.isFinite(tons)) return "—";
  if (tons < 1) return `${fmt(tons * 1000, lang, 0)} kg`;
  if (tons < 1000) return `${fmt(tons, lang, 0)} t`;
  if (tons < 1e6) return `${fmt(tons / 1e3, lang, 1)} kt`;
  return `${fmt(tons / 1e6, lang, 1)} Mt`;
}

function Field({ label, unit, value, onChange }) {
  return (
    <label className="cfield">
      {label}
      <span>
        <input type="text" inputMode="decimal" value={value} onChange={(e) => onChange(e.target.value)} />
        {unit && <em>{unit}</em>}
      </span>
    </label>
  );
}
function Rows({ rows }) {
  return (
    <dl className="cres">
      {rows.map(([k, v]) => (
        <div key={k}>
          <dt>{k}</dt>
          <dd>{v}</dd>
        </div>
      ))}
    </dl>
  );
}

let lastPos = null; // pəncərə yenidən açılanda sonuncu yerində qalsın

export default function Calculator({ c, lang, selected, closeLabel, onClose }) {
  // ---- sürüşdürmə (başlıqdan tut) ----
  const panel = useRef(null);
  const drag = useRef(null);
  const [pos, setPos] = useState(
    () => lastPos || { x: Math.max(8, (window.innerWidth - Math.min(540, window.innerWidth - 16)) / 2), y: 72 }
  );
  const place = (x, y) => {
    const w = panel.current?.offsetWidth || 0;
    const next = { x: Math.min(Math.max(x, 80 - w), window.innerWidth - 80), y: Math.min(Math.max(y, 0), window.innerHeight - 48) };
    lastPos = next;
    setPos(next);
  };
  const onDown = (e) => {
    if (e.target.closest("button")) return; // ✕ düyməsi sürüşdürməni başlatmasın
    drag.current = { dx: e.clientX - pos.x, dy: e.clientY - pos.y };
    e.currentTarget.setPointerCapture?.(e.pointerId);
  };
  const onMove = (e) => {
    if (drag.current) place(e.clientX - drag.current.dx, e.clientY - drag.current.dy);
  };
  const onUp = () => {
    drag.current = null;
  };
  const onKey = (e) => {
    const step = e.shiftKey ? 80 : 20;
    const d = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] }[e.key];
    if (d) {
      e.preventDefault();
      place(pos.x + d[0], pos.y + d[1]);
    }
  };
  useEffect(() => {
    const onResize = () => place(pos.x, pos.y);
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  });

  const [tab, setTab] = useState("arrival");
  const [model, setModel] = useState("crust");
  const [cvp, setCvp] = useState("6.0");
  const [cvs, setCvs] = useState("3.5");
  const [epi, setEpi] = useState("100");
  const [depth, setDepth] = useState("10");
  const [lag, setLag] = useState("12");
  const [dist, setDist] = useState("60");
  const [time, setTime] = useState("10");
  const [amp, setAmp] = useState("23");
  const [lagM, setLagM] = useState("24");
  const [magIn, setMagIn] = useState("");

  const v = model === "custom" ? { vp: num(cvp), vs: num(cvs) } : MODELS[model];
  const badModel = !(v.vp > 0 && v.vs > 0 && v.vs < v.vp);
  const canUse = selected && selected.distance_km != null;
  const useSelected = () => {
    setEpi(String(selected.distance_km));
    setDepth(String(selected.depth ?? 0));
    setTab("arrival");
  };

  // ---- hesablamalar ----
  const arr = arrival(num(epi), num(depth) || 0, v.vp, v.vs);
  const rLag = distanceFromLag(num(lag), v.vp, v.vs);
  const dep = num(depth);
  const rEpi = rLag != null && dep >= 0 ? epicentral(rLag, dep) : null;
  const sp = speed(num(dist), num(time));
  const wave = sp && !badModel ? nearestWave(sp.kms, v.vp, v.vs) : null;
  const ml = localMagnitude(num(amp), num(lagM));
  const mUsed = Number.isFinite(num(magIn)) ? num(magIn) : ml;
  const joules = energyJoules(mUsed);

  return (
    <section
      ref={panel}
      className="modal calcwin"
      role="dialog"
      aria-label={c.title}
      style={{ left: pos.x, top: pos.y }}
    >
      <div
        className="drawerhead calchead"
        onPointerDown={onDown}
        onPointerMove={onMove}
        onPointerUp={onUp}
        onPointerCancel={onUp}
        onKeyDown={onKey}
        tabIndex={0}
        title={c.dragHint}
        aria-label={c.dragHint}
      >
        <h2>
          <span className="grip" aria-hidden="true">⠿</span> 🧮 {c.title}
        </h2>
        <button onClick={onClose} aria-label={closeLabel} autoFocus>✕</button>
      </div>

        <div className="ctabs" role="tablist">
          {Object.keys(c.tabs).map((k) => (
            <button key={k} role="tab" aria-selected={tab === k} className={tab === k ? "active" : ""} onClick={() => setTab(k)}>
              {c.tabs[k]}
            </button>
          ))}
        </div>

        {tab !== "magnitude" && (
          <>
            <label className="opt">
              {c.model}
              <select value={model} onChange={(e) => setModel(e.target.value)}>
                {Object.keys(c.models).map((k) => <option key={k} value={k}>{c.models[k]}</option>)}
              </select>
            </label>
            {model === "custom" && (
              <div className="crow">
                <Field label={c.vp} value={cvp} onChange={setCvp} unit="km/s" />
                <Field label={c.vs} value={cvs} onChange={setCvs} unit="km/s" />
              </div>
            )}
            {badModel && <p className="cwarn">{c.modelErr}</p>}
          </>
        )}

        {tab === "arrival" && (
          <>
            <div className="crow">
              <Field label={c.epi} value={epi} onChange={setEpi} unit="km" />
              <Field label={c.depth} value={depth} onChange={setDepth} unit="km" />
            </div>
            <button className="reset" onClick={useSelected} disabled={!canUse}>{c.useSelected}</button>
            <p className="chint">{canUse ? c.selectedInfo(selected.place, selected.magnitude) : c.noSelected}</p>
            {arr && !badModel && (
              <Rows rows={[
                [c.r.hypo, `${fmt(arr.r, lang)} km`],
                [c.r.tp, `${fmt(arr.tp, lang)} s`],
                [c.r.ts, `${fmt(arr.ts, lang)} s`],
                [c.r.lag, `${fmt(arr.lag, lang)} s`],
              ]} />
            )}
            {arr && num(epi) > 300 && <p className="cwarn">{c.farWarn}</p>}
          </>
        )}

        {tab === "distance" && (
          <>
            <div className="crow">
              <Field label={c.lag} value={lag} onChange={setLag} unit="s" />
              <Field label={c.depthOpt} value={depth} onChange={setDepth} unit="km" />
            </div>
            {rLag != null && !badModel && (
              <Rows rows={[
                [c.r.hypo, `${fmt(rLag, lang)} km`],
                ...(rEpi != null && dep > 0 ? [[c.r.epi, `${fmt(rEpi, lang)} km`]] : []),
                [c.r.perSec, `${fmt(v.vp * v.vs / (v.vp - v.vs), lang, 2)} km/s`],
              ]} />
            )}
            {rLag > 300 && <p className="cwarn">{c.farWarn}</p>}
          </>
        )}

        {tab === "speed" && (
          <>
            <div className="crow">
              <Field label={c.dist} value={dist} onChange={setDist} unit="km" />
              <Field label={c.time} value={time} onChange={setTime} unit="s" />
            </div>
            {sp && (
              <Rows rows={[
                [c.r.speed, `${fmt(sp.kms, lang, 2)} km/s`],
                ["", `${fmt(sp.ms, lang, 0)} m/s · ${fmt(sp.kmh, lang, 0)} km/h`],
                ...(!badModel ? [[c.r.which, c.wave[wave || "none"]]] : []),
              ]} />
            )}
          </>
        )}

        {tab === "magnitude" && (
          <>
            <div className="crow">
              <Field label={c.amp} value={amp} onChange={setAmp} unit="mm" />
              <Field label={c.lag} value={lagM} onChange={setLagM} unit="s" />
            </div>
            <Rows rows={[[c.r.ml, ml == null ? "—" : fmt(ml, lang, 2)]]} />
            <Field label={c.magIn} value={magIn} onChange={setMagIn} />
            {joules != null && (
              <Rows rows={[
                [c.r.energy, <Sci key="e" x={joules} />],
                [c.r.tnt, fmtTnt(tntTons(joules), lang)],
              ]} />
            )}
          </>
        )}

        <p className="cnote">{c.note}</p>
    </section>
  );
}