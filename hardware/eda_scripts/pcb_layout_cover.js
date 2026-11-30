const L = {"name": "cover", "pcb": "5e5c8334ca7968d6", "outline": [[118.11, 255.91], [3346.46, 255.91], [3346.46, 3937.01], [629.92, 3937.01], [118.11, 3425.2]], "parts": {"J4": [275.59, 2598.43, 90], "R1": [2913.39, 767.72, 0], "D1": [2913.39, 590.55, 0], "SW1": [787.4, 2480.31, 0], "SW2": [1299.21, 2480.31, 0], "SW3": [1811.02, 2480.31, 0], "SW4": [2322.83, 2480.31, 0], "SW5": [2834.65, 2480.31, 0], "SW6": [787.4, 2047.24, 0], "SW7": [1299.21, 2047.24, 0], "SW8": [1811.02, 2047.24, 0], "SW9": [2322.83, 2047.24, 0], "SW10": [2834.65, 2047.24, 0], "SW11": [787.4, 1456.69, 0], "SW12": [1299.21, 1456.69, 0], "SW13": [944.88, 590.55, 0], "SW14": [2047.24, 590.55, 0]}, "holes": [[314.96, 472.44, 43.31], [3149.61, 3740.16, 43.31], [3149.61, 1181.1, 43.31]]};
// Apply board outline, NPTH holes and component placement, then report courtyard overlaps.
// Prepended by the runner: const L = <layout.json board entry>;
// Coordinates arrive in mil, Cartesian (Y up). Polygon sources are SVG (Y down) -> negate Y.
await eda.dmt_EditorControl.openDocument(L.pcb);
await new Promise(r => setTimeout(r, 2500));
// 1. remove old outline / holes on the board-outline layer
const oldLines = ((await eda.pcb_PrimitivePolyline.getAll()) || []).filter(p => p.getState_Layer() === 11);
if (oldLines.length) await eda.pcb_PrimitivePolyline.delete(oldLines.map(p => p.getState_PrimitiveId()));
// 2. outline
const src = [];
L.outline.forEach(([x, y], i) => { if (i === 1) src.push('L'); src.push(x, -y); });
const outline = await eda.pcb_PrimitivePolyline.create('', 11, eda.pcb_MathPolygon.createPolygon(src), 8);
// 3. NPTH holes as circular cutouts on the outline layer
let holes = 0;
for (const [x, y, r] of L.holes) {
  const h = await eda.pcb_PrimitivePolyline.create('', 11, eda.pcb_MathPolygon.createPolygon(['CIRCLE', x, -y, r]), 6);
  if (h) holes++;
}
// 4. placement
const comps = (await eda.pcb_PrimitiveComponent.getAll()) || [];
const byRef = Object.fromEntries(comps.map(c => [c.getState_Designator(), c]));
const missing = [];
for (const [ref, [x, y, rot]] of Object.entries(L.parts)) {
  const c = byRef[ref];
  if (!c) { missing.push(ref); continue; }
  await eda.pcb_PrimitiveComponent.modify(c.getState_PrimitiveId(), { x, y, rotation: rot, layer: 1 });
}
await eda.pcb_Document.save();
await new Promise(r => setTimeout(r, 2000));
// 5. read back bboxes, check pairwise overlap (5 mil margin) and board containment
const boxes = [];
for (const c of (await eda.pcb_PrimitiveComponent.getAll()) || []) {
  const bb = await eda.pcb_Primitive.getPrimitivesBBox([c.getState_PrimitiveId()]);
  boxes.push({ ref: c.getState_Designator(), ...bb });
}
const ov = [];
for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
  const a = boxes[i], b = boxes[j], m = 5;
  if (a.minX < b.maxX - m && b.minX < a.maxX - m && a.minY < b.maxY - m && b.minY < a.maxY - m)
    ov.push(a.ref + '/' + b.ref);
}
const xs = L.outline.map(p => p[0]), ys = L.outline.map(p => p[1]);
const bx = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
const outside = boxes.filter(b => b.minX < bx[0] - 30 || b.maxX > bx[1] + 30 || b.minY < bx[2] || b.maxY > bx[3]).map(b => b.ref);
return { outline: !!outline, holes, placed: Object.keys(L.parts).length - missing.length, missing, overlaps: ov, outside,
         sample: boxes.filter(b => ['U1', 'J1', 'J2', 'J3', 'J4'].includes(b.ref)).map(b => [b.ref, Math.round(b.minX), Math.round(b.minY), Math.round(b.maxX), Math.round(b.maxY)]) };
