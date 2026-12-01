// Export manufacturing files for one PCB: Gerber zip, BOM (csv, UTF-16 from EasyEDA), pick-and-place
// (csv, UTF-16 TAB), plus top/bottom PNG renders. tools/jlc_files.py converts BOM/CPL to JLC format.
// __CLI__.args = { pcb: "<uuid>", dir: "<abs dir>/", name: "mainboard" }
const a = __CLI__.args || {};
await eda.dmt_EditorControl.openDocument(a.pcb);
await new Promise(r => setTimeout(r, 2500));
const out = {};
const save = async (file, name) => file ? eda.sys_FileSystem.saveFileToFileSystem(a.dir + name, file, undefined, true) : 'no file';
out.gerber = await save(await eda.pcb_ManufactureData.getGerberFile(a.name + '_gerber'), a.name + '_gerber.zip');
out.bom = await save(await eda.pcb_ManufactureData.getBomFile(a.name + '_bom', 'csv'), a.name + '_bom_eda.csv');
out.cpl = await save(await eda.pcb_ManufactureData.getPickAndPlaceFile(a.name + '_cpl', 'csv', 'mm'), a.name + '_cpl_eda.csv');
try {
  await eda.pcb_Document.zoomToBoardOutline();
  await new Promise(r => setTimeout(r, 1500));
  const tabs = await eda.dmt_EditorControl.getSplitScreenTree();
  const img = await eda.dmt_EditorControl.getCurrentRenderedAreaImage();
  out.render = await save(img, a.name + '_layout.png');
} catch (e) { out.render = 'ERR ' + String(e).slice(0, 160); }
return out;
