// Global Deal Hunter : prend la dernière version du widget, puis l'affiche.
const adresse = "https://raw.githubusercontent.com/pedro432143219-prog/global-deal-hunter-public/main/autonome/";
let f = FileManager.local();
const icloud = f.isFileStoredIniCloud(module.filename);
if (icloud) f = FileManager.iCloud();
const copie = f.joinPath(f.documentsDirectory(), "gdh-widget.js");
try {
  const demande = new Request(adresse + "widget.js");
  demande.timeoutInterval = 15;
  const texte = await demande.loadString();
  if (texte.startsWith("// Global Deal Hunter")) f.writeString(copie, texte);
} catch (erreur) {} // hors ligne : la copie gardée suffit
if (icloud) await f.downloadFileFromiCloud(copie);
await importModule("gdh-widget").lancer(adresse);
