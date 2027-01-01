// Usage: node crosscheck.js scene.json ref.json (ref = list of {cfg,x,y,sinr_db|null,serving,los}) -> prints max abs SINR difference (dB) between this JS model and Python's reference values
const fs = require("fs"); const B = require("./beamscape.js");
const scene = JSON.parse(fs.readFileSync(process.argv[2])), ref = JSON.parse(fs.readFileSync(process.argv[3]));
let worst = 0, n = 0, mism = 0;
for (const r of ref) {
  const o = B.evaluatePoint(scene, r.cfg, r.x, r.y);
  const rn = r.sinr_db === null;
  if (rn !== Number.isNaN(o.sinr_db)) { mism++; continue; }
  if (rn) continue;
  worst = Math.max(worst, Math.abs(o.sinr_db - r.sinr_db)); if (o.serving !== r.serving || o.los !== r.los) mism++; n++;
}
console.log(JSON.stringify({ points: n, max_abs_sinr_diff_db: worst, serving_or_los_mismatches: mism }));
