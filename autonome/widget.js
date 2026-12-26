// Global Deal Hunter : le widget sans Claude, pour l'app gratuite Scriptable.
// Lit offres.json, réécrit quatre fois par jour sur GitHub par veille.py. Rien d'autre n'est envoyé ni demandé.
const NOM = "Global Deal Hunter", ADRESSE = "https://raw.githubusercontent.com/pedro432143219-prog/global-deal-hunter-public/main/autonome/", AIDE = "https://github.com/pedro432143219-prog/global-deal-hunter-public#si-les-offres-ne-se-renouvellent-plus";
const NUIT = "#0E1420", PUITS = "#1B2536", OR = "#FFC938", ENCRE = "#17130A", BLANC = "#FFFFFF", GRIS = "#B9C4D6", MENTHE = "#8FE3B0", CORAIL = "#FFA394";
const F = FileManager.local(), chemin = n => F.joinPath(F.libraryDirectory(), n), CACHE = chemin("gdh-offres.json"), VU = chemin("gdh-vu.json");
const lire = (p, sinon) => { try { return JSON.parse(F.readString(p)); } catch (e) { return sinon; } };
const MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];
const deux = n => String(n).padStart(2, "0"), iso = t => t.getFullYear() + "-" + deux(t.getMonth() + 1) + "-" + deux(t.getDate());
const jour = s => s ? +s.slice(8, 10) + "\u00A0" + MOIS[+s.slice(5, 7) - 1] : "";
const euro = x => (x % 1 ? x.toFixed(2).replace(".", ",") : String(x)).replace(/\B(?=(\d{3})+(?!\d))/g, "\u00A0") + "\u00A0€";
const rond = x => euro(x >= 20 ? Math.round(x) : x), env = o => o.environ ? "≈\u00A0" : "";
const ETAT = { confirmee: { mot: "Confirmée", signe: "checkmark.seal.fill", teinte: MENTHE }, non_verifiee: { mot: "Non vérifiée", signe: "questionmark.circle.fill", teinte: OR }, finie: { mot: "Expirée", signe: "xmark.circle.fill", teinte: CORAIL } };
const RISQUE = ["", ["faible", "Vendeur connu et offre bien recoupée."], ["moyen", "Offre peu recoupée ou vendeur à vérifier. Lis l'annonce avant de donner ta carte bancaire."], ["élevé", "Offre non recoupée ou erreur de prix : la commande peut être annulée."]];

async function charger(base) {
  try {
    const r = new Request(base + "offres.json?t=" + Math.floor(Date.now() / 600000)); r.timeoutInterval = 15;
    const d = await r.loadJSON(); if (Array.isArray(d.offres) && d.offres.length) { F.writeString(CACHE, JSON.stringify(d)); d.enLigne = true; return d; }
  } catch (e) {}
  return lire(CACHE, null);
}
function trier(d) { // une offre dont la date est passée est « expirée », même si les données sont vieilles ; la pépite passe devant
  const auj = iso(new Date());
  for (const o of d.offres) if (o.fini || (o.fin && o.fin < auj)) { o.fini = true; o.statut = "finie"; }
  const vives = d.offres.filter(o => !o.fini); vives.sort((a, b) => (b.id === d.pepite) - (a.id === d.pepite)); return { vives, finies: d.offres.filter(o => o.fini) };
}
function fraicheur(at) {
  const t = new Date(at), h = (Date.now() - t) / 36e5, heure = t.getHours() + "\u00A0h\u00A0" + deux(t.getMinutes());
  return { vieux: h > 36, mot: iso(t) === iso(new Date()) ? "à " + heure : h < 48 ? "hier à " + heure : "il y a " + Math.round(h / 24) + " jours" };
}
const adresse = o => { const u = URLScheme.forRunningScript(); return u + (u.includes("?") ? "&" : "?") + "offre=" + encodeURIComponent(o ? o.id : ""); };

// ---------- l'alerte : une seule par pépite, une seule si la recherche s'arrête
const arretee = d => !!d.enLigne && Date.now() - new Date(d.at) > 3 * 864e5; // hors ligne, on ne sait pas
async function alerter(d) {
  const vu = lire(VU, null), o = d.offres.find(x => x.id === d.pepite && !x.fini), n = new Notification(), arret = arretee(d); n.sound = "default"; n.openURL = adresse(o);
  if (!vu) { // première fois : montre que les alertes marchent (l'iPhone demande alors son accord)
    if (!config.runsInApp) return;
    n.title = "Global Deal Hunter"; n.body = "Les alertes sont activées. Tu seras prévenu dès qu'une offre exceptionnelle apparaît.";
  } else if (arret) { if (vu.arret === d.at) return; n.title = "Global Deal Hunter"; n.body = "Aucune nouvelle offre depuis 3 jours : la recherche automatique s'est arrêtée. Touche ici pour la relancer."; n.openURL = AIDE;
  } else { if (!o || o.ids.includes(vu.pepite)) return; n.title = "Pépite : " + o.titre; n.body = [rond(o.prix) + (o.normal ? " au lieu de " + env(o) + rond(o.normal) : ""), "fiabilité " + o.score + "/100", o.fin && "jusqu'au " + jour(o.fin)].filter(Boolean).join(" · "); }
  try { await n.schedule(); F.writeString(VU, JSON.stringify({ pepite: arret && vu ? vu.pepite : d.pepite || "", arret: arret ? d.at : "" })); } catch (e) {}
}

// ---------- le widget
const C = (h, a = 1) => new Color(h, a);
let mini = 0.75; // un texte trop long rapetisse jusque-là ; presque pas sur un grand iPhone, où il y a la place
const haute = (s, h) => { s.size = new Size(0, h); s.centerAlignContent(); return s; }; // sans hauteur réservée, l'iPhone rapetisse tous les textes
function texte(s, t, taille, couleur, gras, lignes = 1) { const x = s.addText(t); x.font = gras ? Font.boldSystemFont(taille) : Font.systemFont(taille); x.textColor = C(couleur); x.lineLimit = lignes; x.minimumScaleFactor = mini; return x; }
function signe(s, nom, taille, couleur) { const i = s.addImage(SFSymbol.named(nom).image); i.imageSize = new Size(taille, taille); i.tintColor = C(couleur); return i; }
function talon(s, o, l, h, taille, bas) { // le ticket doré qui porte le prix
  const t = s.addStack(); t.layoutVertically(); t.size = new Size(l, h); t.cornerRadius = Math.min(16, h / 3); t.backgroundColor = C(o.fini ? PUITS : OR); t.addSpacer();
  for (const [m, n, g] of [[rond(o.prix), taille, true], bas && o.normal ? ["au lieu de " + env(o) + rond(o.normal), 11, false] : null].filter(Boolean)) { const r = t.addStack(); r.addSpacer(); texte(r, m, n, o.fini ? GRIS : ENCRE, g).minimumScaleFactor = 0.6; r.addSpacer(); }
  t.addSpacer();
}
const suite = (o, long) => o.fini ? "Expirée" : o.statut === "confirmee" ? o.score + "/100" + (o.fin ? (long ? " · jusqu'au " : " · fin ") + jour(o.fin) : long ? " · fin non annoncée" : "") : (long ? "Non vérifiée · " : "À vérifier · ") + o.score + "/100";
function etat(s, o, taille, long) { const m = s.addStack(); m.centerAlignContent(); const e = ETAT[o.statut]; signe(m, e.signe, taille + 1, e.teinte); m.addSpacer(4); texte(m, suite(o, long), taille, GRIS); }
const economie = o => !o.fini && o.normal > o.prix ? "−" + rond(o.normal - o.prix) : "";
const court = o => o.court || o.titre; // le titre d'une ligne de l'écran d'accueil
const chez = o => { const v = o.vendeur || ""; return v.includes(".") || v.length + court(o).length > 34 || o.fini || court(o).toLowerCase().includes(v.toLowerCase()) ? "" : v; };
const ou = (o, large) => { const p = o.pays, t = p.join(", "); return p.length < 2 || t.length <= (large ? 19 : 10) ? t : p.includes("France") ? "France +" + (large ? "\u00A0" + (p.length - 1) + "\u00A0pays" : p.length - 1) : p.length + " pays"; };
function rangee(w, o, h, large) { // le prix, l'offre, et à droite ce qu'on gagne (sinon chez qui) puis le pays
  const r = haute(w.addStack(), h); r.url = adresse(o); talon(r, o, 66, h, 15); r.addSpacer(10);
  const c = r.addStack(); c.layoutVertically(); const a = haute(c.addStack(), 17); c.addSpacer(Math.min(3, h - 31)); const b = haute(c.addStack(), 14), gain = economie(o), qui = large ? chez(o) : "";
  texte(a, court(o), 14, o.fini ? GRIS : BLANC, true).minimumScaleFactor = court(o).length > 34 ? 0.75 : mini; a.addSpacer(); a.addSpacer(8); if (gain) texte(a, gain, 14, MENTHE, true); else if (qui) texte(a, qui, 12, GRIS);
  etat(b, o, 11.5, true); b.addSpacer(); b.addSpacer(8); texte(b, ou(o, large), 11.5, GRIS);
}
function entete(w, d, reste) {
  const f = fraicheur(d.at), t = haute(w.addStack(), 16); texte(t, "Offres du jour", 13, OR, true); t.addSpacer();
  texte(t, f.vieux ? "Données de " + f.mot.replace("il y a", "") : reste > 0 ? "+" + reste + " autre" + (reste > 1 ? "s" : "") : "", 11.5, f.vieux ? CORAIL : GRIS);
}
function hauteur() { const e = Device.screenSize(), h = Math.max(e.width, e.height); return h >= 956 ? [176, 394] : h >= 926 ? [170, 382] : h >= 896 ? [169, 379] : h >= 844 ? [158, 354] : h >= 780 ? [155, 345] : h >= 736 ? [157, 357] : h >= 667 ? [148, 324] : [141, 311]; }
function dessiner(d, famille) {
  const w = new ListWidget(); w.backgroundColor = C(NUIT); w.refreshAfterDate = new Date(Date.now() + 36e5); w.url = adresse();
  if (!d) { w.setPadding(16, 16, 16, 16); texte(w, "Global Deal Hunter", 14, OR, true); w.addSpacer(6); texte(w, "Pas encore d'offres. Vérifie ta connexion, puis touche ici.", 13, BLANC, false, 4); w.addSpacer(); return w; }
  const { vives, finies } = trier(d), heure = Math.floor(Date.now() / 36e5), toutes = [...vives, ...finies], [hp, hg] = hauteur(), large = hg >= 379; mini = large ? 0.9 : 0.75;
  const frais = d.pepite && vives[0] && vives[0].id === d.pepite && Date.now() - new Date(d.pepite_le || d.at) < 864e5, o = vives.length ? vives[frais ? 0 : heure % vives.length] : toutes[0];
  if (famille === "accessoryInline") { w.addText(rond(o.prix) + " · " + court(o)); w.url = adresse(o); return w; }
  if (famille === "accessoryCircular") { w.addAccessoryWidgetBackground = true; for (const [t, n, g] of [[String(vives.length), 22, true], ["offres", 11, false]]) { const r = haute(w.addStack(), Math.ceil(n * 1.2)); r.addSpacer(); texte(r, t, n, BLANC, g); r.addSpacer(); } return w; }
  if (famille === "accessoryRectangular") { texte(haute(w.addStack(), 34), court(o), 14, BLANC, true, 2); texte(haute(w.addStack(), 15), rond(o.prix) + (o.normal ? " au lieu de " + env(o) + rond(o.normal) : "") + " · " + o.score + "/100", 12, BLANC); w.url = adresse(o); return w; }
  if (famille === "small") { // une offre, une autre chaque heure
    w.setPadding(12, 12, 12, 12); w.url = adresse(o); talon(w, o, hp - 24, 62, 27, true); w.addSpacer(8); texte(haute(w.addStack(), 34), court(o), 14, BLANC, true, 2); w.addSpacer(); etat(haute(w.addStack(), 14), o, 11.5); return w;
  }
  const grand = famille !== "medium", n = grand ? (hg >= 379 ? 7 : hg >= 340 ? 6 : 5) : 3, titre = grand || hp >= 150, liste = grand || !vives.length ? toutes : vives, pages = grand ? 1 : Math.ceil(liste.length / n);
  const debut = grand || frais ? 0 : Math.max(0, Math.min((heure % pages) * n, liste.length - n)), vus = liste.slice(debut, debut + n), plein = vus.length === n, marge = grand ? 16 : 12, h = grand ? 38 : Math.floor((hp - 24 - (titre ? 34 : 12)) / 3); w.setPadding(marge, 14, marge, 14);
  if (titre) entete(w, d, vives.length - vus.filter(x => !x.fini).length);
  vus.forEach((x, i) => { if (i || titre) plein ? w.addSpacer() : w.addSpacer(6); rangee(w, x, h, large); }); // les lignes se répartissent sur toute la hauteur
  if (grand && d.bourse) { const b = d.bourse; w.addSpacer(); const r = haute(w.addStack(), 16); r.url = adresse({ id: "bourse" }); signe(r, "chart.line.uptrend.xyaxis", 13, GRIS); r.addSpacer(6); texte(r, "Bourse : " + b.nom + ", " + euro(b.cours) + " (" + pourcent(b.variation) + ")", 12, GRIS); r.addSpacer(); } else if (!plein) w.addSpacer();
  return w;
}
const pourcent = x => (x > 0 ? "+" : "−") + String(Math.abs(x)).replace(".", ",") + "\u00A0%";

// ---------- la fiche complète, dans l'app
const e = t => String(t == null ? "" : t).replace(/ ([:;!?%€»])/g, "\u00A0$1").replace(/« /g, "«\u00A0").replace(/[&<>"']/g, c => "&#" + c.charCodeAt(0) + ";"), sur = u => /^https:\/\//.test(u || "") ? e(u) : "";
const bouton = (u, mot, fort) => sur(u) ? `<a class="b${fort ? " fort" : ""}" href="${sur(u)}">${e(mot)}</a>` : "", bloc = (t, x) => x ? `<section><h3>${t}</h3>${x}</section>` : "", liste = (l, c) => l.length ? `<ul class="${c}">${l.map(x => `<li>${x}</li>`).join("")}</ul>` : "";
function carte(o, ouverte) {
  const m = ETAT[o.statut], gain = o.normal ? o.normal - o.prix : 0, k = o.controles, cible = o.lien !== o.page ? o.lien : o.direct || o.lien, votes = o.votes.map(v => `<a href="${sur(v.lien)}">${(v.unite || (v.site === "OzBargain" ? "votes" : "degres")) === "votes" ? e(v.points) + " vote" + (v.points > 1 ? "s" : "") : "Popularité " + e(v.points.toLocaleString("fr-FR")) + "°"} et ${e(v.avis)} commentaire${v.avis > 1 ? "s" : ""} sur ${e(v.site)}</a>`);
  const code = (o.conditions.find(x => x.startsWith("Code : ")) || "").slice(7), cond = o.conditions.filter(x => !x.startsWith("Code : ")).map(e);
  return `<details id="${e(o.id)}" class="${o.statut}"${ouverte ? " open" : ""}><summary><div class="talon"><b>${rond(o.prix)}</b>${o.normal ? `<small>au lieu de ${env(o)}${rond(o.normal)}</small>` : ""}</div>
<div class="tete"><h2>${e(o.titre)}</h2><p>${e(o.sous)}</p><p class="etat"><i>${o.fini ? "✕" : o.statut === "confirmee" ? "✓" : "?"}</i> ${m.mot} · ${o.score}/100${o.fini ? "" : o.fin ? " · jusqu'au " + jour(o.fin) : ""}</p></div></summary>
<p class="resume">${e(o.resume)}</p>
<div class="chiffres"><div><small>Prix normal</small><b>${o.normal ? env(o) + rond(o.normal) : "Non indiqué"}</b></div><div><small>Prix promo</small><b>${rond(o.prix)}</b></div><div><small>Économie</small><b>${gain > 0 ? env(o) + rond(gain) : "–"}</b>${gain > 0 ? `<small>${Math.round(100 * gain / o.normal)}\u00A0% de moins</small>` : ""}</div></div>
<div class="chiffres petits"><div><small>Pays</small><b>${e(o.pays.join(", "))}</b></div><div><small>Trouvée</small><b>${jour(o.trouve)}</b></div><div><small>${o.fini ? "Expirée" : "Disponible"}</small><b>${o.fini ? jour(o.fin) || "Oui" : o.fin ? "Jusqu'au " + jour(o.fin) : "Oui, fin non annoncée"}</b></div></div>
${o.fini ? "" : bouton(cible, o.genre === "appli" && /apps\.apple\.com/.test(o.lien) ? "Ouvrir dans l'App Store" : cible === o.page ? "Voir l'offre et comment en profiter" : "Profiter de l'offre", true)}${code ? `<p class="code">Code à saisir <b>${e(code)}</b></p>` : ""}${o.fini || cible !== o.page ? bouton(o.page, "Annonce et mode d'emploi") : ""}
${bloc("Conditions", liste(cond, "tirets") + o.savoir.map(x => `<blockquote>${e(x)}<cite>Extrait de l'annonce${o.traduit ? ", traduit" : ""}</cite></blockquote>`).join("") || "<p>Aucune condition particulière repérée dans l'annonce.</p>")}
<div class="deux">${bloc("Points positifs", liste(o.plus.map(e), "plus"))}${bloc("Points négatifs", liste(o.moins.map(e), "moins"))}</div>
${bloc("Avis des utilisateurs", o.avis.map(a => `<blockquote>${e(a.texte)}<cite>${e(a.qui)}${a.date ? ", " + jour(a.date) + " " + a.date.slice(0, 4) : ""}${a.vo ? ", traduit" : ""}</cite>${a.vo ? `<small lang="en">${e(a.vo)}</small>` : ""}</blockquote>`).join("") + (o.app && o.app.note ? `<p>${String(o.app.note).replace(".", ",")}/5 sur l'App Store, ${e(o.app.notes.toLocaleString("fr-FR"))} notes.</p>` : "") + (votes.length ? `<p class="votes">${votes.join("<br>")}</p>` : "") || "<p>Pas encore d'avis publié.</p>")}
${bloc("Fiabilité : " + o.score + " sur 100", `<div class="jauge"><span style="width:${o.score}%"></span></div>` + liste([[k.active, "Annonce ouverte et active"], [k.pays, "Vue dans plusieurs pays ou sites"], [k.votes, "Très bien notée par les utilisateurs"], [k.vendeur, "Vendeur connu"], [k.prix, "Prix normal indiqué"], [k.lien, "Lien ouvert et vérifié"]].map(([x, t]) => `<span class="${x ? "oui" : "non"}">${x ? "✓" : "✕"}</span> ${t}`), "controles"))}
${bloc("Risque " + RISQUE[o.risque][0], `<p>${e(RISQUE[o.risque][1])}</p>`)}
<p class="pied">Annonce rouverte et vérifiée le ${jour(o.vu)}</p></details>`;
}
function sources(d) { // combien d'annonces, sur combien de sites ; la liste s'ouvre d'un toucher
  const l = d.sources || d.sites.map(nom => ({ nom, pays: "", lues: 1 })), pays = [...new Set(l.map(x => x.pays))], n = d.sites.length, vus = new Set(l.filter(x => x.lues && x.pays && x.pays !== "Monde").map(x => x.pays)).size;
  return `<details class="sites"><summary><p>${e(d.lues.toLocaleString("fr-FR"))} annonces lues sur ${n} site${n > 1 ? "s" : ""}${vus > 1 ? " de " + vus + " pays" : ""}${d.prevus > n ? ", " + (d.prevus - n) + " injoignable" + (d.prevus - n > 1 ? "s" : "") + " cette fois" : ""}. <u>Voir la liste</u></p></summary>${pays.map(p => `<p>${p ? "<b>" + e(p) + "</b> " : ""}${l.filter(x => x.pays === p).map(x => e(x.nom) + (d.sources ? x.lues ? " " + e(x.lues.toLocaleString("fr-FR")) : " non lu" : "")).join(", ")}</p>`).join("")}</details>`;
}
function page(d, choix) {
  const { vives, finies } = trier(d), f = fraicheur(d.at), b = d.bourse;
  return `<!DOCTYPE html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>Global Deal Hunter</title><style>
*{box-sizing:border-box;margin:0}body{background:${NUIT};color:${BLANC};font:17px/1.42 -apple-system,system-ui,sans-serif;padding:20px 16px 48px;-webkit-text-size-adjust:100%;max-width:620px;margin:auto}h1{font-size:30px;line-height:1.15;letter-spacing:-.4px}.maj{color:${GRIS};font-size:15px;margin:6px 0 20px}.vieux{color:${CORAIL}}
details{background:${PUITS};border-radius:20px;margin:0 0 12px;padding:14px;overflow:hidden}summary{display:flex;gap:14px;align-items:center;list-style:none;cursor:pointer}summary::-webkit-details-marker{display:none}.talon{flex:0 0 96px;min-height:72px;border-radius:14px;background:${OR};color:${ENCRE};display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:8px 4px}.talon b{font-size:24px;line-height:1.1}.talon small{font-size:12px;line-height:1.2;margin-top:3px}.tete{min-width:0}h2{font-size:18px;line-height:1.25}.tete p{color:${GRIS};font-size:14px;margin-top:3px;line-height:1.3}.tete .etat{color:${BLANC}}.etat i{font-style:normal;font-weight:700;color:${MENTHE}}.non_verifiee .etat i{color:${OR}}.finie .etat i{color:${CORAIL}}.finie .talon{background:#2C3B52;color:${GRIS}}.finie h2{color:${GRIS}}
.resume{margin:18px 0 0}.chiffres{display:flex;gap:16px;margin:18px 0}.chiffres div{flex:1}.chiffres small{display:block;color:${GRIS};font-size:13px}.chiffres b{font-size:19px;white-space:nowrap}.petits b{font-size:15px;line-height:1.3;white-space:normal;display:block;font-weight:600}.b{display:block;text-align:center;text-decoration:none;color:${BLANC};background:#2C3B52;border-radius:14px;padding:14px;font-weight:600;margin-top:10px}.fort{background:${OR};color:${ENCRE}}.code{text-align:center;color:${GRIS};font-size:15px;margin-top:14px}.code b{color:${BLANC};font-size:19px;letter-spacing:.6px;-webkit-user-select:all;user-select:all;margin-left:6px}
section{margin-top:22px}h3{font-size:15px;color:${OR};margin-bottom:8px}ul{list-style:none;padding:0}li{padding-left:20px;position:relative;margin-bottom:6px;font-size:16px}.tirets li:before{content:"–";position:absolute;left:4px;color:${GRIS}}.plus li:before{content:"+";position:absolute;left:2px;color:${MENTHE};font-weight:700}.moins li:before{content:"−";position:absolute;left:2px;color:${CORAIL};font-weight:700}.deux{display:flex;gap:16px}.deux section{flex:1;min-width:0}
blockquote{font-size:16px;margin:0 0 12px;padding-left:12px;border-left:3px solid #3A4B66}cite{display:block;font-style:normal;font-size:13px;color:${GRIS};margin-top:3px}blockquote small{display:block;color:${GRIS};font-size:13px;line-height:1.35;margin-top:3px;font-style:italic}.votes a,.maj a{color:${GRIS}}.votes{font-size:15px;line-height:1.7}.jauge{height:8px;border-radius:4px;background:#2C3B52;overflow:hidden;margin:2px 0 12px}.jauge span{display:block;height:100%;border-radius:4px;background:${MENTHE}}.non_verifiee .jauge span{background:${OR}}.controles li{padding:0;font-size:15px}.oui{color:${MENTHE};font-weight:700}.non{color:${CORAIL};font-weight:700}.pied{color:${GRIS};font-size:14px;margin-top:20px}.titre{font-size:20px;margin:28px 0 12px}.note{color:${GRIS};font-size:13px;margin-top:12px}.sites{background:none;border-radius:0;padding:0;margin:24px 0 0;color:${GRIS};font-size:14px}.sites p{margin-top:6px}.sites summary p{margin:0}.sites b{color:${BLANC};font-weight:600}
@media(max-width:350px){.deux{display:block}.talon{flex-basis:84px}}</style>
<h1>Global Deal Hunter</h1><p class="maj${f.vieux ? " vieux" : ""}">${vives.length} offre${vives.length > 1 ? "s" : ""}, mises à jour ${f.mot}</p>${arretee(d) ? `<p class="maj"><a href="${AIDE}">La recherche automatique s'est arrêtée. Voir comment la relancer</a></p>` : ""}
${vives.map(o => carte(o, o.id === choix)).join("")}${finies.length ? `<h2 class="titre">Expirées</h2>${finies.map(o => carte(o, o.id === choix)).join("")}` : ""}
${b ? `<h2 class="titre">Bourse</h2><details id="bourse"${choix === "bourse" ? " open" : ""}><summary><div class="talon"><b>${euro(b.cours)}</b><small>${pourcent(b.variation)}</small></div><div class="tete"><h2>${e(b.nom)}</h2><p>L'action à moins de 1 € qui bouge le plus à Paris</p></div></summary><p class="resume">Tu peux perdre toute ta mise. C'est une information, pas un conseil.</p>${bouton(b.lien, "Voir le cours")}<p class="pied">Cours lu le ${jour(b.le)} sur Boursorama.</p></details>` : ""}
${sources(d)}<p class="note">Aucune intelligence artificielle : le tri suit des règles fixes et le score additionne les 6 contrôles affichés. Les textes étrangers sont traduits automatiquement.</p>
<script>var x=document.querySelector("details[open]");if(x)x.scrollIntoView();document.querySelectorAll("details").forEach(function(a){a.addEventListener("toggle",function(){if(a.open)document.querySelectorAll("details[open]").forEach(function(b){if(b!==a)b.open=false})})})</script></html>`;
}

const direct = module.filename.split("/").pop() === Script.name() + ".js"; // choisi dans le réglage du widget, ou lancé par le texte collé (chargeur.js) ?
async function actualiser(base) { // le script garde sa dernière version ; un texte incomplet ou abîmé est refusé
  try {
    const r = new Request(base + "widget.js"); r.timeoutInterval = 15; const t = await r.loadString();
    if (!t.startsWith("// " + NOM) || !t.trimEnd().endsWith("// fin")) return;
    try { new Function(t); new (Object.getPrototypeOf(async function () {}).constructor)(t); } catch (e) { if (e instanceof SyntaxError) return; } // comme module, puis comme script
    (F.isFileStoredIniCloud(module.filename) ? FileManager.iCloud() : F).writeString(module.filename, t);
  } catch (e) {}
}
async function passage(base) {
  const [d] = await Promise.all([charger(base), direct ? actualiser(base) : null]); if (d) await alerter(d);
  if (config.runsInWidget || config.runsInAccessoryWidget) { Script.setWidget(dessiner(d, config.widgetFamily)); Script.complete(); return; }
  if (!d) { const a = new Alert(); a.title = "Pas encore d'offres"; a.message = "Vérifie ta connexion internet, puis réessaie."; a.addAction("OK"); await a.present(); Script.complete(); return; }
  const v = new WebView(); v.shouldAllowRequest = r => { if (!/^https?:/.test(r.url)) return true; Safari.open(r.url); return false; }; // les liens s'ouvrent dans Safari
  await v.loadHTML(page(d, (args.queryParameters || {}).offre)); await v.present(true); Script.complete();
}
let encours = null; module.exports.lancer = base => encours = encours || passage(base); // un seul passage, même lancé et importé à la fois
if (direct) { // « await » n'existe pas dans un module : là, c'est le texte collé qui appelle lancer()
  try { await (module.exports.lancer(ADRESSE)); } catch (e) { if (!(e instanceof ReferenceError && /await/.test(e.message))) throw e; }
}
// fin
