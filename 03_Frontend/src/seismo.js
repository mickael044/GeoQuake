// Seysmik dalğa hesablamaları (sadələşdirilmiş: sabit sürət, düz xətt). Təlim və qiymətləndirmə üçündür.
export const MODELS = {
  crust: { vp: 6.0, vs: 3.5 },   // kontinental qabıq, dərslik qiymətləri
  crust2: { vp: 6.5, vs: 3.75 }, // orta qabıq (Vp/Vs ≈ 1.73)
  mantle: { vp: 8.1, vs: 4.5 },  // üst mantiya
};
const finite = (...xs) => xs.every((x) => Number.isFinite(x));

// Hiposentrə qədər məsafə (km): episentr məsafəsi + dərinlik
export const hypocentral = (epiKm, depthKm = 0) => Math.hypot(epiKm, depthKm);
export const epicentral = (hypoKm, depthKm = 0) => (hypoKm > depthKm ? Math.sqrt(hypoKm ** 2 - depthKm ** 2) : 0);

// P və S dalğalarının gəlmə vaxtı (saniyə)
export function arrival(epiKm, depthKm, vp, vs) {
  if (!finite(epiKm, depthKm, vp, vs) || epiKm < 0 || depthKm < 0 || vp <= 0 || vs <= 0 || vs >= vp) return null;
  const r = hypocentral(epiKm, depthKm);
  return { r, tp: r / vp, ts: r / vs, lag: r / vs - r / vp };
}
// S–P fərqindən hiposentr məsafə (km): r = Δt · Vp·Vs / (Vp − Vs)
export function distanceFromLag(lagS, vp, vs) {
  if (!finite(lagS, vp, vs) || lagS < 0 || vp <= 0 || vs <= 0 || vs >= vp) return null;
  return (lagS * vp * vs) / (vp - vs);
}
// Orta sürət (km/s) = məsafə / vaxt
export function speed(distKm, timeS) {
  if (!finite(distKm, timeS) || distKm < 0 || timeS <= 0) return null;
  const kms = distKm / timeS;
  return { kms, ms: kms * 1000, kmh: kms * 3600 };
}
// Hansı dalğaya yaxındır (±20 %)
export function nearestWave(kms, vp, vs) {
  if (Math.abs(kms - vp) / vp <= 0.2) return "p";
  if (Math.abs(kms - vs) / vs <= 0.2) return "s";
  return null;
}
// Richter nomoqramının düsturu: ML = log10 A(mm) + 3·log10(8·Δt) − 2.92 (A: Wood–Anderson, mm; Δt: S–P, san)
export function localMagnitude(ampMm, lagS) {
  if (!finite(ampMm, lagS) || ampMm <= 0 || lagS <= 0) return null;
  return Math.log10(ampMm) + 3 * Math.log10(8 * lagS) - 2.92;
}
// Gutenberg–Richter: log10 E(J) = 1.5·M + 4.8
export const energyJoules = (m) => (Number.isFinite(m) ? Math.pow(10, 1.5 * m + 4.8) : null);
export const tntTons = (joules) => (Number.isFinite(joules) ? joules / 4.184e9 : null); // 1 ton TNT = 4.184·10⁹ J