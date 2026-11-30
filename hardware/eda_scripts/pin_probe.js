// Place each device temporarily on the open schematic page, read its pins, delete it.
// __CLI__.args = { ids: ["C123", ...] }  ->  { C123: { name, fp, cls, pins: ["1:GND", ...] } }
const out = {};
for (const id of (__CLI__.args || {}).ids || []) {
  try {
    const d = await eda.lib_Device.getByLcscIds(id);
    if (!d) { out[id] = { err: 'not found' }; continue; }
    const c = await eda.sch_PrimitiveComponent.create(d, 4000, 4000, undefined, 0, false, true, true);
    const pid = c.getState_PrimitiveId();
    const pins = await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(pid);
    out[id] = {
      name: d.otherProperty?.['Manufacturer Part'] || d.name,
      fp: d.otherProperty?.['Supplier Footprint'],
      cls: d.otherProperty?.['JLCPCB Part Class'],
      pins: pins.map(p => p.pinNumber + ':' + p.pinName + '@' + (p.x - 4000) + ',' + (p.y - 4000) + 'r' + p.rotation),
    };
    await eda.sch_PrimitiveComponent.delete([pid]);
  } catch (e) { out[id] = { err: String(e) }; }
}
return out;
