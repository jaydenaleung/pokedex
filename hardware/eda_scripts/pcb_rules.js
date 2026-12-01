// Add a "power" track rule (0.5 mm default, 0.25 mm min: the router's power tracks are 0.25-0.4 mm) to the current (JLC 2-layer) rule set,
// overwrite the current PCB rule config with it, and assign the rule to power nets.
// __CLI__.args = { pcb: "<uuid>", nets: ["GND", ...], width: 0.5 }
const a = __CLI__.args || {};
await eda.dmt_EditorControl.openDocument(a.pcb);
await new Promise(r => setTimeout(r, 2000));
const cur = await eda.pcb_Drc.getCurrentRuleConfiguration();
const cfg = JSON.parse(JSON.stringify(cur.config));
cfg.Physics.Track.power = { editName: 'power', unit: 'mm', isSetDefault: false,
  form: { status: 1, data: { '1': { minValue: a.min || 0.25, defaultValue: a.width || 0.5, maxValue: 2.54 } } } };
const saved = await eda.pcb_Drc.saveRuleConfiguration(cfg, 'Pokedex JLC 2L', true);
const over = await eda.pcb_Drc.overwriteCurrentRuleConfiguration(cfg);
const rules = await eda.pcb_Drc.getNetRules();
let n = 0;
for (const r of rules) if (r.type === 'net' && (a.nets || []).includes(r.name)) { r.Track = 'power'; n++; }
const netOk = await eda.pcb_Drc.overwriteNetRules(rules);
await eda.pcb_Document.save();
const check = (await eda.pcb_Drc.getNetRules()).filter(r => r.Track === 'power').map(r => r.name);
return { saved, over, netOk, assigned: n, check, cfgName: await eda.pcb_Drc.getCurrentRuleConfigurationName() };
