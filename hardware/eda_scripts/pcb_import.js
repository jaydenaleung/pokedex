// Open a PCB, import schematic changes (force), and list every component with its bbox size.
// __CLI__.args = { pcb: "<pcb uuid>", sch: "<schematic uuid>" }
const a = __CLI__.args || {};
await eda.dmt_EditorControl.openDocument(a.pcb);
await new Promise(r => setTimeout(r, 2500));
const imported = await eda.pcb_Document.importChanges(a.sch, true);
await new Promise(r => setTimeout(r, 4000));
const comps = (await eda.pcb_PrimitiveComponent.getAll()) || [];
const list = [];
for (const c of comps) {
  const id = c.getState_PrimitiveId();
  const bb = await eda.pcb_Primitive.getPrimitivesBBox([id]);
  list.push({ ref: c.getState_Designator(), x: c.getState_X(), y: c.getState_Y(), rot: c.getState_Rotation(),
              layer: c.getState_Layer(), w: bb ? Math.round(bb.maxX - bb.minX) : null, h: bb ? Math.round(bb.maxY - bb.minY) : null,
              cx: bb ? Math.round((bb.maxX + bb.minX) / 2 - c.getState_X()) : null, cy: bb ? Math.round((bb.maxY + bb.minY) / 2 - c.getState_Y()) : null });
}
await eda.pcb_Document.save();
const origin = await eda.pcb_Document.getCanvasOrigin();
return { imported, n: list.length, origin, list };
