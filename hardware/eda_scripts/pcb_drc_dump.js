// Run DRC on a PCB and write a compact JSON of the errors (positions in mm, Y up) for tools/router.py --fix.
// __CLI__.args = { pcb: "<uuid>", out: "<abs path .json>", rebuild: true|false }
const a = __CLI__.args || {};
await eda.dmt_EditorControl.openDocument(a.pcb);
await new Promise(r => setTimeout(r, 2000));
if (a.rebuild) {
  await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
  await new Promise(r => setTimeout(r, 3000));
}
const drc = await eda.pcb_Drc.check(true, false, true);
const flat = [];
const walk = (n) => {
  if (!n) return;
  if (Array.isArray(n)) { n.forEach(walk); return; }
  const kids = n.children || n.list || n.items || n.errors;
  if (kids && kids.length) walk(kids); else flat.push(n);
};
walk(drc);
const MM = 0.254;   // DRC positions are in 10 mil units
const errs = flat.map(e => {
  const d = (e.explanation && e.explanation.errData) || {};
  const p = e.pos || d.position || {};
  return {
    type: e.errorType, obj: e.errorObjType, net: e.net || null,
    o1: (e.obj1 && e.obj1.suffix) || d.obj1Suffix || null, o2: (e.obj2 && e.obj2.suffix) || d.obj2Suffix || null,
    x: p.x * MM, y: p.y * MM, layers: d.layerIds || null,
    line: d.line ? [[d.line._start.x * MM, d.line._start.y * MM], [d.line._end.x * MM, d.line._end.y * MM]] : null,
    min: d.minDistance != null ? d.minDistance * MM : null, need: d.clearance != null ? d.clearance * MM : null,
  };
});
const rats = await eda.pcb_Document.getRatlines();
const blob = new Blob([JSON.stringify({ count: errs.length, errors: errs }, null, 0)], { type: 'application/json' });
const saved = a.out ? await eda.sys_FileSystem.saveFileToFileSystem(a.out, blob, undefined, true) : null;
const by = {};
for (const e of errs) { const k = e.type + ' > ' + e.obj + (e.net ? ' > ' + e.net : ''); by[k] = (by[k] || 0) + 1; }
return { saved, count: errs.length, by, ratlines: (rats && (rats.items || rats).length) || 0 };
