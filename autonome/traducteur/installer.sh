#!/bin/sh
# Installe le traducteur libre de Firefox (moteur Bergamot et modèles de Mozilla), en vérifiant l'empreinte de chaque fichier.
set -e; cd "$(dirname "$0")"; mkdir -p modeles
juste() { [ -f "$2" ] && echo "$1  $2" | sha256sum -c --status; }
pris() { curl -fsSL --retry 3 -m 120 --proto '=https' -o "$2" "$1"; }
JS=748b2418418a2ffc6e70721aeb10098d8e6fb589ea156b91f4ae8bc3490d8f7a WASM=95a2b58dd6773bf1b3f345d71f9149928b9f75f4ec9c9064c0b3e42c298671b2
if ! juste $JS moteur.js || ! juste $WASM moteur.wasm; then
  t=$(mktemp -d); pris https://registry.npmjs.org/@browsermt/bergamot-translator/-/bergamot-translator-0.4.9.tgz "$t/p.tgz"; tar -xzf "$t/p.tgz" -C "$t"
  cp "$t"/package/worker/bergamot-translator-worker.js moteur.js; cp "$t"/package/worker/bergamot-translator-worker.wasm moteur.wasm; rm -r "$t"
fi
grep -v '^#' liste.txt | { while read -r sha f url; do juste "$sha" "$f" || pris "$url" "$f" & done; wait; }
grep -v '^#' liste.txt | while read -r sha f url; do juste "$sha" "$f" || { echo "abîmé : $f"; exit 1; }; done
juste $JS moteur.js && juste $WASM moteur.wasm && echo "Traducteur prêt"
