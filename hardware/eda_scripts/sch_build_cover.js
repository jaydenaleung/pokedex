const DATA = {"page": "b84a3bdef2fc6c2b", "size": [1655, 1170], "parts": [{"ref": "J4", "lcsc": "C19191130", "pins": {"16": "GND", "15": "GND", "14": "ROW0", "13": "ROW1", "12": "ROW2", "11": "COL0", "10": "COL1", "9": "COL2", "8": "COL3", "7": "COL4", "6": "LED_COVER", "5": "GND", "4": "GND", "3": "GND", "2": "GND", "1": "GND", "17": "GND", "18": "GND"}, "x": 260, "y": 740}, {"ref": "R1", "lcsc": "C23138", "value": "330R", "pins": {"1": "LED_COVER", "2": "LCOV_A"}, "x": 450, "y": 1020}, {"ref": "D1", "lcsc": "C2296", "pins": {"1": "LCOV_A", "2": "GND"}, "x": 600, "y": 1020}, {"ref": "SW1", "lcsc": "C318884", "value": "1", "pins": {"1": "ROW0", "2": "ROW0", "3": "COL0", "4": "COL0"}, "x": 750, "y": 1020}, {"ref": "SW2", "lcsc": "C318884", "value": "2", "pins": {"1": "ROW0", "2": "ROW0", "3": "COL1", "4": "COL1"}, "x": 900, "y": 1020}, {"ref": "SW3", "lcsc": "C318884", "value": "3", "pins": {"1": "ROW0", "2": "ROW0", "3": "COL2", "4": "COL2"}, "x": 1050, "y": 1020}, {"ref": "SW4", "lcsc": "C318884", "value": "4", "pins": {"1": "ROW0", "2": "ROW0", "3": "COL3", "4": "COL3"}, "x": 1200, "y": 1020}, {"ref": "SW5", "lcsc": "C318884", "value": "5", "pins": {"1": "ROW0", "2": "ROW0", "3": "COL4", "4": "COL4"}, "x": 1350, "y": 1020}, {"ref": "SW6", "lcsc": "C318884", "value": "6", "pins": {"1": "ROW1", "2": "ROW1", "3": "COL0", "4": "COL0"}, "x": 1500, "y": 1020}, {"ref": "SW7", "lcsc": "C318884", "value": "7", "pins": {"1": "ROW1", "2": "ROW1", "3": "COL1", "4": "COL1"}, "x": 450, "y": 900}, {"ref": "SW8", "lcsc": "C318884", "value": "8", "pins": {"1": "ROW1", "2": "ROW1", "3": "COL2", "4": "COL2"}, "x": 600, "y": 900}, {"ref": "SW9", "lcsc": "C318884", "value": "9", "pins": {"1": "ROW1", "2": "ROW1", "3": "COL3", "4": "COL3"}, "x": 750, "y": 900}, {"ref": "SW10", "lcsc": "C318884", "value": "0", "pins": {"1": "ROW1", "2": "ROW1", "3": "COL4", "4": "COL4"}, "x": 900, "y": 900}, {"ref": "SW11", "lcsc": "C318884", "value": "BACK", "pins": {"1": "ROW2", "2": "ROW2", "3": "COL0", "4": "COL0"}, "x": 1050, "y": 900}, {"ref": "SW12", "lcsc": "C318884", "value": "OK", "pins": {"1": "ROW2", "2": "ROW2", "3": "COL1", "4": "COL1"}, "x": 1200, "y": 900}, {"ref": "SW13", "lcsc": "C318884", "value": "MODE", "pins": {"1": "ROW2", "2": "ROW2", "3": "COL2", "4": "COL2"}, "x": 1350, "y": 900}, {"ref": "SW14", "lcsc": "C318884", "value": "SEARCH", "pins": {"1": "ROW2", "2": "ROW2", "3": "COL3", "4": "COL3"}, "x": 1500, "y": 900}]};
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
