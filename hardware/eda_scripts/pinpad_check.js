// For each LCSC id: compare schematic symbol pin numbers with footprint pad numbers.
// __CLI__.args = { ids: [...] }  -> { id: { name, cls, pins, pads, missingPads, extraPads } }
const out = {};
for (const id of (__CLI__.args || {}).ids || []) {
  try {
    const d = await eda.lib_Device.getByLcscIds(id);
    if (!d) { out[id] = { err: 'not found' }; continue; }
    const c = await eda.sch_PrimitiveComponent.create(d, 4000, 4000, undefined, 0, false, true, true);
    const pid = c.getState_PrimitiveId();
    const pins = (await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(pid)).map(p => p.pinNumber + ':' + p.pinName);
    await eda.sch_PrimitiveComponent.delete([pid]);
    const g = await eda.lib_Footprint.getGeometry(d.footprint.uuid, d.footprint.libraryUuid);
    const pads = [...new Set((g?.pads || []).map(p => String(p.padNumber ?? p.number)))];
    const pinNums = pins.map(s => s.split(':')[0]);
    out[id] = { name: d.otherProperty?.['Manufacturer Part'], cls: d.otherProperty?.['JLCPCB Part Class'],
      pins: pins.join(' '), pads: pads.join(' '),
      missingPads: pinNums.filter(n => !pads.includes(n)), extraPads: pads.filter(n => !pinNums.includes(n)) };
  } catch (e) { out[id] = { err: String(e).slice(0, 200) }; }
}
return out;
