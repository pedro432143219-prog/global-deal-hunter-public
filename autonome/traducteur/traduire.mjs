// traduire.mjs : traduit en français, sans service en ligne. Entrée : {"de": ["..."], "en": [...], "es": [...]} ; sortie : la même forme, avec [traduction, confiance] (0 = sûre, plus bas = douteuse).
// Moteur Bergamot (celui de Firefox) et modèles de Mozilla, licence MPL 2.0 : installer.sh les télécharge, rien d'eux n'est dans le dépôt.
import fs from "node:fs"; import vm from "node:vm"; import zlib from "node:zlib";
const here = import.meta.dirname, texts = JSON.parse(fs.readFileSync(0, "utf8"));
const read = name => fs.existsSync(name) ? fs.readFileSync(name) : zlib.gunzipSync(fs.readFileSync(name + ".gz"));
const GEMM = { int8_prepare_a: "int8PrepareAFallback", int8_prepare_b: "int8PrepareBFallback", int8_prepare_b_from_transposed: "int8PrepareBFromTransposedFallback", int8_prepare_b_from_quantized_transposed: "int8PrepareBFromQuantizedTransposedFallback",
  int8_prepare_bias: "int8PrepareBiasFallback", int8_multiply_and_add_bias: "int8MultiplyAndAddBiasFallback", int8_select_columns_of_b: "int8SelectColumnsOfBFallback" };
const M = await new Promise((done, fail) => {
  const Module = { print: () => {}, printErr: () => {}, onRuntimeInitialized: () => done(Module), onAbort: fail,
    instantiateWasm: (info, accept) => { WebAssembly.instantiate(read(here + "/moteur.wasm"), { ...info, wasm_gemm: Object.fromEntries(Object.entries(GEMM).map(([k, f]) => [k, (...a) => Module.asm[f](...a)])) }).then(x => accept(x.instance)).catch(fail); return {}; } };
  globalThis.Module = Module; vm.runInThisContext(fs.readFileSync(here + "/moteur.js", "utf8"), { filename: "moteur.js" });
});
const put = (name, align) => { const b = read(`${here}/modeles/${name}.bin`), m = new M.AlignedMemory(b.length, align); m.getByteArrayView().set(b); return m; };
const service = new M.BlockingService({ cacheSize: 0 }), models = {};
const model = pair => models[pair] ??= (() => { const v = new M.AlignedMemoryList(); v.push_back(put(pair + ".vocab", 64));
  return new M.TranslationModel("beam-size: 1\nnormalize: 1.0\nword-penalty: 0\ncpu-threads: 0\ngemm-precision: int8shiftAlphaAll\nskip-cost: false\nalignment: soft\nquiet: true\nquiet-translation: true\nmax-length-break: 128\nmini-batch-words: 1024\nworkspace: 128\nmax-length-factor: 2.0\n", put(pair + ".model", 256), put(pair + ".lex", 64), v, null); })();
const out = {};
for (const [lang, list] of Object.entries(texts)) {
  if (!list.length) { out[lang] = []; continue; }
  const input = new M.VectorString(), options = new M.VectorResponseOptions(); for (const t of list) { input.push_back(t.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")); options.push_back({ alignment: false, html: true, qualityScores: true }); }
  const r = lang === "en" ? service.translate(model("enfr"), input, options) : service.translateViaPivoting(model(lang + "en"), model("enfr"), input, options);
  out[lang] = list.map((_, i) => { const h = r.get(i).getTranslatedText(), notes = [...h.matchAll(/sentence-score="(-?[\d.]+)"/g)].map(x => +x[1]);
    return [h.replace(/<[^>]*>/g, "").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, "&"), Math.min(0, ...notes)]; }); }
console.log(JSON.stringify(out)); process.exit(0);
