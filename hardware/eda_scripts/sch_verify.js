// Save the open schematic page, write its Protel2 netlist to disk, run strict verbose ERC.
// __CLI__.args = { page: "<schematic page uuid>", out: "<abs path .net>" }
const a = __CLI__.args || {};
await eda.dmt_EditorControl.openDocument(a.page);
await new Promise(r => setTimeout(r, 2000));
await eda.sch_Document.save();
await new Promise(r => setTimeout(r, 15000));   // editor needs time to settle after a big build
const netlist = await eda.sch_Netlist.getNetlist('Protel2');
let saved = null;
if (a.out) {
  const blob = new Blob([netlist], { type: 'text/plain' });
  saved = await eda.sys_FileSystem.saveFileToFileSystem(a.out, blob, undefined, true);
}
const erc = (await eda.sch_Drc.check(true, false, true)) || [];
const errs = erc.map(e => ({ type: e.type, rule: e.rule, who: (e.primitives || []).map(p => (p.designator ? p.designator + '.' : '') + (p.name || p.primitiveId)).join(' ') }));
return { netlistLen: (netlist || '').length, saved, ercCount: errs.length,
         ercByType: errs.reduce((m, e) => (m[e.type] = (m[e.type] || 0) + 1, m), {}), erc: errs.slice(0, 60) };
