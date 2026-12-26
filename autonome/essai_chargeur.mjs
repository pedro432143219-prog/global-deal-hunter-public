// Contrôle de chargeur.js sans iPhone : première fois, hors ligne, page d'erreur, script gardé dans iCloud. Usage : node essai_chargeur.mjs
import fs from "node:fs"; import path from "node:path"; import vm from "node:vm";
const code = fs.readFileSync(path.join(import.meta.dirname, "chargeur.js"), "utf8"), fautes = [];
async function essai(nom, { reponse, disque = {}, icloud = false }, voulu) {
  let lance = ""; const gere = lieu => ({ isFileStoredIniCloud: () => icloud, joinPath: (a, b) => a + "/" + b, documentsDirectory: () => lieu, writeString: (p, t) => { disque[p] = t; }, downloadFileFromiCloud: async p => { if (!(p in disque)) throw Error("module absent"); } });
  const g = { module: { filename: "/x.js" }, FileManager: { local: () => gere("/local"), iCloud: () => gere("/icloud") }, Request: class { constructor(u) { this.u = u; } async loadString() { if (!reponse) throw Error("hors ligne"); return reponse; } },
    importModule: n => { const t = disque[(icloud ? "/icloud/" : "/local/") + n + ".js"]; if (!t) throw Error("module absent"); return { lancer: async u => { lance = t + " @ " + u; } }; } };
  let vu; try { await vm.runInNewContext("(async () => {" + code + "\n})()", g); vu = lance; } catch (e) { vu = e.message; } if (!vu.startsWith(voulu)) fautes.push(nom + " : " + vu);
}
const V1 = "// Global Deal Hunter 1", V2 = "// Global Deal Hunter 2";
await essai("première fois", { reponse: V1 }, V1 + " @ https://"); await essai("nouvelle version", { reponse: V2, disque: { "/local/gdh-widget.js": V1 } }, V2); await essai("hors ligne", { disque: { "/local/gdh-widget.js": V1 } }, V1);
await essai("page d'erreur", { reponse: "404: Not Found", disque: { "/local/gdh-widget.js": V1 } }, V1); await essai("iCloud", { reponse: V1, icloud: true }, V1); await essai("jamais chargé", {}, "module absent");
console.log(fautes.length ? fautes.join("\n") : "Chargeur juste"); process.exit(fautes.length ? 1 : 0);
