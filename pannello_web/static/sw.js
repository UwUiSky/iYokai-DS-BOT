// Riceve le notifiche di iYokai anche ad app chiusa. Non salva pagine: i dati della persona non restano sul dispositivo.
"use strict";
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("push", (e) => {
  let dati = {};
  try { dati = e.data ? e.data.json() : {}; } catch { /* corpo rovinato: si mostra solo il nome */ }
  e.waitUntil(self.registration.showNotification(String(dati.titolo || "iYokai"), {
    body: String(dati.testo || ""), icon: "/static/icona-192.png",
  }));
});
self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  e.waitUntil((async () => {
    const aperte = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
    if (aperte.length) {
      await aperte[0].focus();
      try { await aperte[0].navigate("/app/avvisi"); return; } catch { /* la finestra non si può spostare: se ne apre una */ }
    }
    await self.clients.openWindow("/app/avvisi");
  })());
});
