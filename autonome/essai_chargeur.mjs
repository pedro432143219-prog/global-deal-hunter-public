// Contrôle de l'installation sans iPhone, avec les vrais chargeur.js, widget.js et offres.json. Usage : node essai_chargeur.mjs [adresse en ligne]
import fs from "node:fs"; import path from "node:path"; import vm from "node:vm"; import { execFileSync } from "node:child_process";
const ici = n => process.argv[2] ? execFileSync("curl", ["-sSf", "-m", "20", process.argv[2] + n], { encoding: "utf8", maxBuffer: 1e8 }) : fs.readFileSync(path.join(import.meta.dirname, n), "utf8");
const COLLE = ici("chargeur.js"), WIDGET = ici("widget.js"), OFFRES = ici("offres.json"), fautes = [], NOM = "Global Deal Hunter.js";
const rien = () => new Proxy(function () {}, { get: (t, k) => k === "then" ? undefined : k === Symbol.toPrimitive ? () => "0" : rien(), apply: () => rien(), construct: () => rien(), set: () => true });
async function lancer(script, { disque, dossier = "/groupe/", famille, ligne = WIDGET, reseau = true, icloud = false }) { // un script du dossier de l'app, lancé dans l'app ou par un widget
  const vu = { alertes: 0, gestion: "" }, gere = nom => ({ isFileStoredIniCloud: () => icloud, joinPath: (a, b) => a + "/" + b, libraryDirectory: () => "/lib", readString: p => { if (!(p in disque)) throw Error("absent"); return disque[p]; }, writeString: (p, t) => { disque[p] = t; if (p.endsWith(NOM)) vu.gestion = nom; }, downloadFileFromiCloud: async p => { if (!(p in disque)) throw Error("absent"); } });
  const G = () => ({ console, encodeURIComponent, FileManager: { local: () => gere("local"), iCloud: () => gere("icloud") }, Request: class { constructor(u) { this.u = u; } async loadString() { if (!reseau) throw Error("hors ligne"); return this.u.includes("widget.js") ? ligne : OFFRES; } async loadJSON() { return JSON.parse(await this.loadString()); } },
    config: { runsInApp: !famille, runsInWidget: !!famille, runsInAccessoryWidget: false, widgetFamily: famille }, args: { queryParameters: {} }, Device: { screenSize: () => ({ width: 393, height: 852 }) }, URLScheme: { forRunningScript: () => "scriptable:///run/x" }, Script: { name: () => script.replace(".js", ""), setWidget: () => { vu.widget = (vu.widget || 0) + 1; }, complete: () => { vu.fini = true; } },
    WebView: class { async loadHTML(h) { vu.cartes = h.split("<details id=").length - 1; } async present() { vu.fiche = (vu.fiche || 0) + 1; } }, Notification: class { async schedule() { vu.alertes++; } }, Alert: rien(), Safari: rien(), ListWidget: rien(), Color: rien(), Font: rien(), SFSymbol: rien(), Size: rien(),
    importModule: n => { // un module n'est pas « async » dans l'app
      const m = { exports: {}, filename: dossier + n + ".js" }; if (!disque[m.filename]) throw Error("module absent"); vm.runInNewContext("(function () {" + disque[m.filename] + "\n})()", { ...G(), module: m }); return m.exports; } });
  try { await vm.runInNewContext("(async () => {" + disque[dossier + script] + "\n})()", { ...G(), module: { exports: {}, filename: dossier + script } }); } catch (e) { vu.erreur = e.message; } return vu;
}
const voir = (nom, bon, vu) => { if (!bon) fautes.push(nom + " : " + JSON.stringify(vu)); }, COLLEE = "Untitled Script.js";
for (const icloud of [false, true]) { const disque = { ["/groupe/" + COLLEE]: COLLE }, o = { disque, icloud }; let v = await lancer(COLLEE, o);
  voir("installation", v.fiche === 1 && v.cartes >= 5 && v.alertes === 1 && v.fini && disque["/groupe/" + NOM] === WIDGET && v.gestion === (icloud ? "icloud" : "local"), v);
  v = await lancer(NOM, { ...o, famille: "large" }); voir("widget choisi sous son nom", v.widget === 1 && v.fini && !v.alertes, v);
  v = await lancer(COLLEE, { ...o, famille: "small" }); voir("widget choisi avec le texte collé", v.widget === 1 && v.fini, v);
  v = await lancer(NOM, { ...o, famille: "small", reseau: false }); voir("hors ligne", v.widget === 1 && !v.erreur, v); v = await lancer(COLLEE, { ...o, famille: "small", reseau: false }); voir("hors ligne, texte collé", v.widget === 1 && !v.erreur, v);
  const neuf = WIDGET.replace(/\/\/ fin\s*$/, "// deux\n// fin\n"); v = await lancer(NOM, { ...o, ligne: neuf }); voir("nouvelle version", disque["/groupe/" + NOM] === neuf && v.fiche === 1, v);
  for (const [n, t] of [["texte coupé", WIDGET.slice(0, 9000)], ["page d'erreur", "404: Not Found"], ["texte abîmé", WIDGET.replace("function trier(d) {", "function trier(d {")]]) { v = await lancer(NOM, { ...o, famille: "medium", ligne: t }); voir(n, disque["/groupe/" + NOM] === neuf && v.widget === 1, v); }
  const renomme = { ["/groupe/" + NOM]: COLLE }; v = await lancer(NOM, { disque: renomme, icloud }); voir("texte collé renommé", !v.erreur && renomme["/groupe/" + NOM] === WIDGET && v.fiche === 1, v); }
console.log(fautes.length ? fautes.join("\n") : "Installation juste"); process.exit(fautes.length ? 1 : 0);
