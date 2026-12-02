const L = {"name": "mainboard", "pcb": "e33dcd1f4ea25f16", "outline": [[118.11, 393.7], [3818.9, 393.7], [3818.9, 4330.71], [118.11, 4330.71]], "parts": {"U1": [1220.47, 2992.13, 0], "C6": [748.03, 3480.31, 0], "C7": [748.03, 3409.45, 0], "R7": [590.55, 3480.31, 0], "C8": [590.55, 3409.45, 0], "R8": [1633.86, 2519.69, 90], "SW10": [1555.12, 2263.78, 0], "J5": [2047.24, 3740.16, 0], "J1": [299.21, 3622.05, 270], "R5": [492.13, 3838.58, 90], "R6": [492.13, 3405.51, 90], "D1": [629.92, 3917.32, 0], "C5": [629.92, 4015.75, 0], "J6": [1062.99, 1771.65, 0], "Q1": [1299.21, 1870.08, 0], "R3": [1299.21, 2027.56, 0], "R4": [1437.01, 2027.56, 0], "C1": [1830.71, 2539.37, 90], "C2": [1830.71, 2342.52, 90], "U2": [2007.87, 2440.94, 0], "L1": [2224.41, 2440.94, 0], "C3": [2421.26, 2539.37, 90], "C4": [2421.26, 2342.52, 90], "R1": [2007.87, 2578.74, 0], "R2": [2007.87, 2303.15, 0], "R9": [1751.97, 3523.62, 90], "R10": [1751.97, 3397.64, 90], "C9": [1850.39, 3397.64, 90], "J2": [2519.69, 2716.54, 90], "Q2": [2933.07, 3326.77, 0], "R11": [3051.18, 3326.77, 90], "C10": [2736.22, 3385.83, 90], "C11": [2834.65, 3385.83, 90], "R12": [2677.17, 3228.35, 90], "R29": [2578.74, 3228.35, 90], "Q7": [3031.5, 3149.61, 0], "R13": [3169.29, 3149.61, 90], "J3": [3622.05, 2755.91, 270], "Q5": [1889.76, 1870.08, 0], "Q3": [1889.76, 1712.6, 0], "Q6": [2165.35, 1870.08, 0], "Q4": [2165.35, 1712.6, 0], "R14": [1751.97, 1948.82, 90], "R15": [1751.97, 1653.54, 90], "R16": [2303.15, 1948.82, 90], "R17": [2303.15, 1653.54, 90], "C12": [2027.56, 2007.87, 0], "J7": [2460.63, 1850.39, 0], "D2": [669.29, 4263.78, 0], "D3": [905.51, 4263.78, 0], "R18": [669.29, 4173.23, 0], "R19": [905.51, 4173.23, 0], "Q8": [1102.36, 4192.91, 0], "R20": [1102.36, 4078.74, 0], "D4": [1653.54, 4263.78, 0], "D5": [1968.5, 4263.78, 0], "D6": [2283.46, 4263.78, 0], "R21": [1653.54, 4177.17, 0], "R22": [1968.5, 4177.17, 0], "R23": [2283.46, 4177.17, 0], "D7": [1653.54, 4106.3, 0], "D8": [2125.98, 4106.3, 0], "R24": [1456.69, 4106.3, 0], "R25": [2480.31, 4106.3, 0], "D9": [1653.54, 748.03, 0], "D10": [2125.98, 748.03, 0], "R26": [1653.54, 637.8, 0], "R27": [2125.98, 637.8, 0], "SW1": [3228.35, 1161.42, 0], "SW2": [3228.35, 570.87, 0], "SW3": [2933.07, 866.14, 0], "SW4": [3523.62, 866.14, 0], "SW5": [629.92, 1023.62, 0], "SW6": [1496.06, 1417.32, 0], "SW7": [2283.46, 1417.32, 0], "SW8": [629.92, 1968.5, 0], "SW9": [3622.05, 3937.01, 0], "R28": [3444.88, 3937.01, 90]}, "holes": [[236.22, 511.81, 43.31], [3740.16, 2165.35, 43.31], [1299.21, 4271.65, 43.31], [1062.99, 1625.98, 59.06], [2460.63, 2007.87, 49.21]]};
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
