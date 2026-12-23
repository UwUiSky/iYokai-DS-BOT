// Pagina «Avvisi» dell'app web: accende e spegne le notifiche di questo dispositivo. I testi stanno nella pagina.
"use strict";
(async () => {
  const riquadro = document.getElementById("notifiche");
  if (!riquadro) return;
  const mostra = (stato) => riquadro.querySelectorAll("[data-stato]").forEach((e) => { e.hidden = e.dataset.stato !== stato; });
  const errore = document.getElementById("notifiche-errore");
  if (!("serviceWorker" in navigator) || !("PushManager" in window) || !("Notification" in window)) return mostra("installa");

  const byte = (testo) => Uint8Array.from(atob(testo.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
  const testo = (buffer) => btoa(String.fromCharCode(...new Uint8Array(buffer))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  const chiave = riquadro.dataset.chiave;
  const manda = async (azione, iscrizione) => {
    const dati = new URLSearchParams({ csrf: riquadro.dataset.csrf, azione, indirizzo: iscrizione.endpoint });
    if (azione === "salva") {
      dati.set("chiave", testo(iscrizione.getKey("p256dh")));
      dati.set("segreto", testo(iscrizione.getKey("auth")));
    }
    const risposta = await fetch("/app/notifiche", { method: "POST", body: dati, credentials: "same-origin", redirect: "error" });
    if (!risposta.ok) throw new Error(String(risposta.status));
  };
  const prova = async (lavoro) => {
    errore.hidden = true;
    try { await lavoro(); } catch { errore.hidden = false; }
  };

  let registrazione;
  const iscrivi = () => registrazione.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: byte(chiave) });
  const aggiorna = async () => {
    if (Notification.permission === "denied") return mostra("negate");
    let iscrizione = await registrazione.pushManager.getSubscription();
    if (iscrizione && testo(iscrizione.options.applicationServerKey || new ArrayBuffer(0)) !== chiave) {
      await iscrizione.unsubscribe(); // la chiave del bot è cambiata
      iscrizione = await iscrivi();
    }
    if (iscrizione) await manda("salva", iscrizione);
    mostra(iscrizione ? "accese" : "spente");
  };

  document.getElementById("notifiche-accendi").addEventListener("click", () => prova(async () => {
    if (await Notification.requestPermission() === "granted") await iscrivi();
    await aggiorna();
  }));
  document.getElementById("notifiche-spegni").addEventListener("click", () => prova(async () => {
    const iscrizione = await registrazione.pushManager.getSubscription();
    if (iscrizione) {
      await manda("togli", iscrizione);
      await iscrizione.unsubscribe();
    }
    await aggiorna();
  }));
  mostra(""); // finché non si sa com'è questo dispositivo
  await prova(async () => {
    await navigator.serviceWorker.register("/sw.js");
    registrazione = await navigator.serviceWorker.ready;
    await aggiorna();
  });
})();
