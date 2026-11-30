// Schematic builder body. design.py prepends `const DATA = {...};`.
// __CLI__.args = { from: 0, to: 25 }  (batch of parts, per the CLI guide's 20-25 rule)
// For every part: place it, set designator/BOM flag, then for every pin draw a 20-unit
// stub outward from the pin end with the pin's net name (net-by-name connectivity).
const a = __CLI__.args || {};
const from = a.from || 0, to = Math.min(a.to ?? DATA.parts.length, DATA.parts.length);
const L = 20;
await eda.dmt_EditorControl.openDocument(DATA.page);
await new Promise(r => setTimeout(r, 2000));
const devCache = {};
const res = { placed: [], wires: 0, nc: [], unmapped: [], errors: [] };
for (let i = from; i < to; i++) {
  const p = DATA.parts[i];
  try {
    const dev = devCache[p.lcsc] || (devCache[p.lcsc] = await eda.lib_Device.getByLcscIds(p.lcsc));
    if (!dev) throw new Error('device not found ' + p.lcsc);
    const bom = p.bom !== false;
    const c = await eda.sch_PrimitiveComponent.create(dev, p.x, p.y, undefined, 0, false, bom, true);
    const pid = c.getState_PrimitiveId();
    await eda.sch_PrimitiveComponent.modify(pid, { designator: p.ref, addIntoBom: bom });
    const pins = await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(pid);
    for (const pin of pins) {
      let key = null;
      if (Object.prototype.hasOwnProperty.call(p.pins, pin.pinNumber)) key = pin.pinNumber;
      else if (Object.prototype.hasOwnProperty.call(p.pins, pin.pinName)) key = pin.pinName;
      if (key === null) { res.unmapped.push(p.ref + '.' + pin.pinNumber + '(' + pin.pinName + ')'); continue; }
      const net = p.pins[key];
      if (!net) {
        await eda.sch_PrimitivePin.modify(pin.primitiveId, { noConnected: true });
        res.nc.push(p.ref + '.' + pin.pinNumber);
        continue;
      }
      const r = (pin.rotation || 0) * Math.PI / 180;
      const dx = Math.round(Math.cos(r)) * L, dy = Math.round(Math.sin(r)) * L;
      const w = await eda.sch_PrimitiveWire.create([pin.x, pin.y, pin.x + dx, pin.y + dy], net);
      if (!w) res.errors.push('wire failed ' + p.ref + '.' + pin.pinNumber + ' ' + net);
      else res.wires++;
    }
    res.placed.push(p.ref);
  } catch (e) {
    res.errors.push(p.ref + ': ' + String(e));
  }
}
await eda.sch_Document.save();
if (res.errors.length) throw new Error(JSON.stringify(res));
return res;
