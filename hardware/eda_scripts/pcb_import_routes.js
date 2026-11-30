// Import router output (tracks + vias, mm) into the open PCB, add GND pours on both layers, run DRC.
// The runner prepends: const R = <routes json>; const B = { pcb, outline:[[xmil,ymil]...] };
// Args: { clear: true } removes existing tracks/vias/pours first.
// Notes learnt the hard way:
//  * EasyEDA attaches a track to a via only if the via exists when the track is created -> vias first.
//  * Connectivity is endpoint-exact -> every coordinate goes through the same rounding q().
//  * Pour outlines in 'L' polygon mode are rejected by the API; a rectangle is clipped to the board
//    outline by the copper-to-outline rule, so we pour the outline's bounding box.
const a = __CLI__.args || {};
const MIL = 1 / 0.0254;
const q = v => Math.round(v * MIL * 100) / 100;   // mm -> mil, rounded identically everywhere
await eda.dmt_EditorControl.openDocument(B.pcb);
await new Promise(r => setTimeout(r, 2500));
if (a.clear !== false) {
  const ls = await eda.pcb_PrimitiveLine.getAllPrimitiveId(); if (ls?.length) await eda.pcb_PrimitiveLine.delete(ls);
  const vs = await eda.pcb_PrimitiveVia.getAllPrimitiveId(); if (vs?.length) await eda.pcb_PrimitiveVia.delete(vs);
  const ps = await eda.pcb_PrimitivePour.getAllPrimitiveId(); if (ps?.length) await eda.pcb_PrimitivePour.delete(ps);
}
let nl = 0, nv = 0;
const errs = [];
for (const v of R.vias) {
  try {
    const o = await eda.pcb_PrimitiveVia.create(v.net, q(v.x), q(v.y), 0.3 * MIL, 0.6 * MIL, 0, null, null, false);
    if (o) nv++; else errs.push('via ' + v.net);
  } catch (e) { errs.push('via ' + v.net + ' ' + String(e).slice(0, 120)); }
}
for (const t of R.tracks) {
  const layer = t.layer === 0 ? 1 : 2;
  for (let k = 0; k + 1 < t.pts.length; k++) {
    const [x1, y1] = t.pts[k], [x2, y2] = t.pts[k + 1];
    try {
      const l = await eda.pcb_PrimitiveLine.create(t.net, layer, q(x1), q(y1), q(x2), q(y2), t.w * MIL);
      if (l) nl++; else errs.push('line ' + t.net);
    } catch (e) { errs.push('line ' + t.net + ' ' + String(e).slice(0, 120)); }
  }
}
const xs = B.outline.map(p => p[0]), ys = B.outline.map(p => p[1]);
const rect = ['R', Math.min(...xs), -Math.max(...ys), Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys), 0, 0];
const pours = [];
for (const layer of [1, 2]) {
  try {
    const p = await eda.pcb_PrimitivePour.create('GND', layer, eda.pcb_MathPolygon.createPolygon(rect), 'solid', false, 'GND_' + layer, layer, 10, false);
    pours.push(!!p);
  } catch (e) { errs.push('pour ' + String(e).slice(0, 160)); }
}
try { await eda.pcb_PrimitivePour.rebuildAllCopperRegions(); } catch (e) { errs.push('rebuild ' + String(e).slice(0, 160)); }
await eda.pcb_Document.save();
await eda.pcb_Document.startCalculatingRatline();
await new Promise(r => setTimeout(r, 8000));
const rats = await eda.pcb_Document.getRatlines();
const ratItems = rats?.items || rats || [];
const drc = await eda.pcb_Drc.check(true, false, true);
const flat = [];
const walk = (node, path) => {
  if (!node) return;
  if (Array.isArray(node)) { node.forEach(n => walk(n, path)); return; }
  const name = node.name || node.title || node.ruleName || node.type || '';
  const kids = node.children || node.list || node.items || node.errors;
  if (kids && kids.length) walk(kids, path.concat(name));
  else flat.push(path.concat(name).join(' > ') + ' | ' + JSON.stringify(node).slice(0, 300));
};
walk(drc, []);
const byCat = flat.reduce((m, s) => { const k = s.split(' | ')[0].split(' > ').slice(0, 2).join(' > '); m[k] = (m[k] || 0) + 1; return m; }, {});
return { lines: nl, vias: nv, pours, errs: errs.slice(0, 20), ratlines: ratItems.length,
         ratNets: ratItems.reduce((m, r) => (m[r.net] = (m[r.net] || 0) + 1, m), {}),
         drcCount: flat.length, byCat, drc: flat.filter(s => !s.startsWith('Connection')).slice(0, 25).concat(flat.filter(s => s.startsWith('Connection')).slice(0, 8)) };
