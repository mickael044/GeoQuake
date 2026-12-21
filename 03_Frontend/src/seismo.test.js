// Run:  node --test src/seismo.test.js
import test from "node:test";
import assert from "node:assert/strict";
import { MODELS, arrival, distanceFromLag, epicentral, speed, nearestWave, localMagnitude, energyJoules, tntTons } from "./seismo.js";

const near = (a, b, tol = 1e-6) => assert.ok(Math.abs(a - b) <= tol, `${a} !≈ ${b}`);

test("arrival times at 100 km, surface focus (Vp 6.0, Vs 3.5)", () => {
  const a = arrival(100, 0, 6.0, 3.5);
  near(a.tp, 100 / 6.0); near(a.ts, 100 / 3.5); near(a.lag, 100 / 3.5 - 100 / 6.0);
});
test("depth adds to the straight-line distance (3-4-5 triangle)", () => {
  near(arrival(30, 40, 6, 3.5).r, 50);
  near(epicentral(50, 40), 30);
  assert.equal(epicentral(30, 40), 0);
});
test("S–P lag gives the distance back (round trip)", () => {
  const { vp, vs } = MODELS.crust;
  const a = arrival(123.4, 10, vp, vs);
  near(distanceFromLag(a.lag, vp, vs), a.r, 1e-9);
  near(distanceFromLag(1, 6, 3.5), 8.4); // ≈ 8 km per second of S–P
});
test("speed", () => {
  const s = speed(60, 10);
  near(s.kms, 6); near(s.ms, 6000); near(s.kmh, 21600);
  assert.equal(speed(10, 0), null);
});
test("nearest wave", () => {
  assert.equal(nearestWave(6.2, 6.0, 3.5), "p");
  assert.equal(nearestWave(3.4, 6.0, 3.5), "s");
  assert.equal(nearestWave(4.7, 6.0, 3.5), null);
});
test("Richter nomogram formula: 23 mm, S–P 24 s", () => {
  near(localMagnitude(23, 24), 5.29, 0.01);
  near(localMagnitude(10, 1) , 1 + 3 * Math.log10(8) - 2.92);
});
test("energy: M5 ≈ 2·10¹² J ≈ 480 t TNT; +1 magnitude = ×31.6 energy", () => {
  near(energyJoules(5) / 1e12, 1.995, 0.01);
  near(tntTons(energyJoules(5)), 477, 1);
  near(energyJoules(6) / energyJoules(5), Math.pow(10, 1.5), 1e-6);
});
test("invalid input returns null", () => {
  assert.equal(arrival(-1, 0, 6, 3.5), null);
  assert.equal(arrival(10, 0, 3, 5), null);        // Vs ≥ Vp
  assert.equal(distanceFromLag(NaN, 6, 3.5), null);
  assert.equal(localMagnitude(0, 10), null);
  assert.equal(energyJoules(NaN), null);
});