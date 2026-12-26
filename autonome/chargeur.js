// Global Deal Hunter : installe le widget, puis l'ouvre.
const adresse = "https://raw.githubusercontent.com/pedro432143219-prog/global-deal-hunter-public/main/autonome/";
const icloud = FileManager.local().isFileStoredIniCloud(module.filename);
const f = icloud ? FileManager.iCloud() : FileManager.local();
const copie = module.filename.replace(/[^/]+$/, "Global Deal Hunter.js");
try {
  const texte = await new Request(adresse + "widget.js").loadString();
  if (texte.startsWith("// Global Deal Hunter")) f.writeString(copie, texte);
} catch (erreur) {} // hors ligne : la copie gardée suffit
if (icloud) await f.downloadFileFromiCloud(copie);
await importModule("Global Deal Hunter").lancer(adresse);
