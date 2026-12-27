// desktop/prova_finestra/tauri/pagina/finestra.js: la pagina Avvisi (prototipo, D237, #189). Mai innerHTML: i testi degli altri restano testo.
"use strict";
const { invoke } = window.__TAURI__.core;
const $ = (id) => document.getElementById(id);
let stato = null, scelto = -1, pagina = 1;

function crea(tag, testo, attributi = {}) {
  const e = document.createElement(tag);
  e.textContent = testo;
  for (const [k, v] of Object.entries(attributi)) e.setAttribute(k, v);
  return e;
}

function scegli(i) {
  $("elenco").children[scelto]?.setAttribute("aria-selected", "false");
  scelto = i;
  const riga = $("elenco").children[i];
  riga?.setAttribute("aria-selected", "true");
  riga?.scrollIntoView({ block: "nearest" });
  if (riga) $("elenco").setAttribute("aria-activedescendant", riga.id);
  $("apri").disabled = $("letto").disabled = !riga;
}

function vai(i) {
  pagina = i;
  [...$("nav").children].forEach((b, n) => { b.setAttribute("aria-selected", String(n === i)); b.tabIndex = n === i ? 0 : -1; });
  $("titolo").textContent = i === 1 ? stato.testi.titolo : stato.testi.pagine[i];
  $("avvisi").hidden = i !== 1;
  $("altro").hidden = i === 1;
}

async function carica() {
  stato = await invoke("stato", { tipo: $("filtro").selectedIndex });
  const t = stato.testi, filtro = Math.max(0, $("filtro").selectedIndex);
  document.documentElement.lang = t.lingua;
  $("nav").replaceChildren(...t.pagine.map((p, i) => { const b = crea("button", p, { role: "tab" }); b.onclick = () => vai(i); return b; }));
  $("filtro").replaceChildren(...t.tipi.map((x) => crea("option", x)));
  $("filtro").selectedIndex = filtro;
  for (const k of ["aggiorna", "apri", "letto", "tutti"]) $(k).textContent = t[k];
  $("elenco").replaceChildren(...stato.righe.map((r, i) => {
    const li = crea("li", "", { role: "option", id: `r${i}`, "aria-selected": "false" });
    if (!r.letto) li.className = "nuovo";
    li.append(crea("div", `${r.quando}  ${r.titolo}`), crea("div", r.testo));
    return li;
  }));
  $("vuoto").textContent = stato.righe.length ? "" : t.vuoto;
  scegli(-1);
  vai(pagina);
}

$("elenco").onclick = (e) => { const li = e.target.closest("li"); if (li) scegli([...$("elenco").children].indexOf(li)); };
$("elenco").onkeydown = (e) => {
  const passo = { ArrowDown: 1, ArrowUp: -1 }[e.key];
  if (passo) { e.preventDefault(); scegli(Math.min(Math.max(scelto + passo, 0), stato.righe.length - 1)); }
};
$("nav").onkeydown = (e) => {
  const passo = { ArrowDown: 1, ArrowUp: -1 }[e.key];
  if (passo) { e.preventDefault(); vai(Math.min(Math.max(pagina + passo, 0), stato.testi.pagine.length - 1)); $("nav").children[pagina].focus(); }
};
const segna = async (tutti) => { await invoke("segna", { id: tutti ? null : stato.righe[scelto].id }); await carica(); };
$("filtro").onchange = carica;
$("aggiorna").onclick = carica;
$("letto").onclick = $("apri").onclick = () => segna(false);
$("tutti").onclick = () => segna(true);
$("lingua").onclick = async () => { await invoke("lingua"); await carica(); };
$("tema").onclick = () => { const r = document.documentElement; r.dataset.tema = r.dataset.tema === "scuro" ? "chiaro" : "scuro"; };
$("guarda").onclick = () => invoke("guarda");
carica();
