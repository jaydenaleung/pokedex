// Export every pad (net, layer, position, rotation, shape, size) and component bboxes to JSON on disk.
// __CLI__.args = { pcb: "<uuid>", out: "<abs path .json>" }
const a = __CLI__.args || {};
await eda.dmt_EditorControl.openDocument(a.pcb);
await new Promise(r => setTimeout(r, 2000));
const pads = [], comps = [];
for (const c of (await eda.pcb_PrimitiveComponent.getAll()) || []) {
  const id = c.getState_PrimitiveId(), ref = c.getState_Designator();
  const bb = await eda.pcb_Primitive.getPrimitivesBBox([id]);
  comps.push({ ref, x: c.getState_X(), y: c.getState_Y(), rot: c.getState_Rotation(), bbox: bb });
  for (const p of (await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id)) || []) {
    pads.push({ ref, pin: p.padNumber, net: p.net || '', layer: p.layer, x: p.x, y: p.y, rot: p.rotation || 0,
                shape: p.pad?.[0], w: p.pad?.[1], h: p.pad?.[2], hole: p.hole });
  }
}
const data = JSON.stringify({ pads, comps });
const ok = await eda.sys_FileSystem.saveFileToFileSystem(a.out, new Blob([data], { type: 'application/json' }), undefined, true);
return { ok, pads: pads.length, comps: comps.length, nets: [...new Set(pads.map(p => p.net))].length };
