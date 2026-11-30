// Library lookup helper (EasyEDA Pro invoke body).
// __CLI__.args = { ids: ["C123", ...], keys: ["TPS62162", ...], n: 5 }
// Returns compact rows: LCSC id, MPN, JLC class, footprint, short description.
const a = __CLI__.args || {};
const row = d => d && ({
  lcsc: d.otherProperty?.['Supplier Part'],
  mpn: d.otherProperty?.['Manufacturer Part'] || d.name,
  cls: d.otherProperty?.['JLCPCB Part Class'],
  fp: d.otherProperty?.['Supplier Footprint'],
  vin: d.otherProperty?.['Voltage - Supply'] || d.otherProperty?.['Input Voltage'],
  desc: (d.description || '').slice(0, 140),
  uuid: d.uuid, lib: d.libraryUuid,
});
const out = { ids: {}, keys: {} };
for (const id of a.ids || []) {
  try { out.ids[id] = row(await eda.lib_Device.getByLcscIds(id)); }
  catch (e) { out.ids[id] = { err: String(e) }; }
}
for (const k of a.keys || []) {
  try {
    const r = await eda.lib_Device.search(k, undefined, undefined, undefined, a.n || 5, 1);
    let rows = (r || []).map(row);
    if (a.cls) rows = rows.filter(x => (x.cls || '').startsWith(a.cls));
    out.keys[k] = rows;
  } catch (e) { out.keys[k] = { err: String(e) }; }
}
return out;
