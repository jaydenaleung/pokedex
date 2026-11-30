// Delete every component and wire on a schematic page and optionally set the sheet size.
// __CLI__.args = { page: "<uuid>", size: "A3" | undefined }
const a = __CLI__.args || {};
await eda.dmt_EditorControl.openDocument(a.page);
await new Promise(r => setTimeout(r, 2000));
const wires = await eda.sch_PrimitiveWire.getAllPrimitiveId();
if (wires?.length) await eda.sch_PrimitiveWire.delete(wires);
const comps = (await eda.sch_PrimitiveComponent.getAll()) || [];
const ids = comps.filter(c => c.getState_ComponentType() !== 'sheet').map(c => c.getState_PrimitiveId());
if (ids.length) await eda.sch_PrimitiveComponent.delete(ids);
let sized = null;
if (a.size) {
  const info = await eda.dmt_Schematic.getSchematicPageInfo(a.page);
  const keys = Object.keys(info?.titleBlockData || {});
  try {
    sized = await eda.dmt_Schematic.modifySchematicPageTitleBlock(true, { Size: { showTitle: false, showValue: false, value: a.size } });
  } catch (e) { sized = 'ERR ' + String(e) + ' keys=' + keys.join(','); }
}
await eda.sch_Document.save();
await new Promise(r => setTimeout(r, 1500));
const left = ((await eda.sch_PrimitiveComponent.getAll()) || []).map(c => c.getState_ComponentType());
const info2 = await eda.dmt_Schematic.getSchematicPageInfo(a.page);
return { deletedWires: wires?.length || 0, deletedComps: ids.length, left,
         sized, w: info2?.titleBlockData?.Width?.value, h: info2?.titleBlockData?.Height?.value };
